"""Render the single-DCU HPC probe and workload from the same task binding."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import sys

from task_paths import bound_path


SCRIPTS = Path(__file__).resolve().parent
CONTROL = ".onescience/hpc"
INSTALL = ".onescience/hpc-runtime.json"


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def preparation(workspace, resolution_path):
    resolution_path = bound_path(workspace, resolution_path)
    resolution = load(resolution_path)
    cluster = resolution["job_cluster"]
    config = workspace / ".onescience/onescience.json"
    site = load(config.with_name("runsite_result.json"))
    sys.path.insert(0, str(SCRIPTS.parents[1] / "onescience-runsite/scripts"))
    from auto_runsite import verify_handoff

    verify_handoff(site, workspace, config)
    profile = site["execution_profile"]
    if (profile.get("run_site"), profile.get("execution_mode")) != ("local", "slurm"):
        raise ValueError("the HPC launcher requires a native local Slurm site")
    if resolution["status"] != "resolved" or resolution.get("binding", {}).get("site_config_sha256") != site["config_sha256"]:
        raise ValueError("HPC resources differ from the configured Slurm site")
    if (cluster["nodes"], cluster["gpus_per_node"], cluster["ntasks_per_node"]) != (1, 1, 1):
        raise ValueError("the HPC launcher requires a single node, task and DCU")
    controls = workspace / CONTROL
    if controls.resolve() != controls or (workspace / INSTALL).resolve() != workspace / INSTALL:
        raise ValueError("HPC control files must be inside the task workspace")
    program = (workspace / INSTALL)
    installation = load(program)["hpc_runtime"]
    if installation["probe"]["kind"] != "hip":
        raise ValueError("the Slurm HPC launcher requires the declared HIP probe")
    for field, pattern in {
        "partition": r"[A-Za-z0-9_.-]+", "gpu_type": r"[A-Za-z0-9_-]+",
        "cpus_per_task": r"[1-9][0-9]*", "memory": r"[0-9]+[KMGTP]?",
        "time_limit": r"[0-9:-]+",
    }.items():
        if not re.fullmatch(pattern, str(cluster[field])):
            raise ValueError(f"invalid Slurm resource: {field}")
    return cluster, controls, program


def render(workspace, cluster, controls, program, action):
    directives = (
        f"--partition={cluster['partition']}", "--nodes=1", "--ntasks-per-node=1",
        "--gres=dcu:1", f"--cpus-per-task={cluster['cpus_per_task']}",
        f"--mem={cluster['memory']}", f"--time={cluster['time_limit']}",
    )
    command = ["/usr/bin/python3", "-B", str(controls / "hpc_launch.py"), action,
               "--workspace", str(workspace), "--receipt", str(program)]
    return "\n".join(["#!/bin/bash", *(f"#SBATCH {item}" for item in directives),
                      "set -eu", "exec " + shlex.join(command), ""])


def scripts_to_bind():
    return (
        SCRIPTS / "hpc_launch.py",
        SCRIPTS.parents[1] / "onescience-installer/scripts/hpc_runtime.py",
    )


def verify_submission(workspace, job, preflight, script, *, project=None):
    resolution_path = (project or workspace) / job["resource_resolution_path"]
    cluster, controls, program = preparation(workspace, resolution_path)
    if job["channel"] != "local_slurm" or Path(job["target"]["work_dir"]) != workspace:
        raise ValueError("HPC launch must use the bound local Slurm workspace")
    evidence = (preflight or {}).get("hpc_runtime") or {}
    if (evidence.get("status") != "passed" or not evidence.get("job_id") or not evidence.get("node")
            or evidence.get("partition") != cluster["partition"]
            or evidence.get("receipt_sha256") != sha256(program)):
        raise ValueError("a passed compute-node HPC preflight for this runtime is required")
    checks = evidence.get("checks") or {}
    probe = load(program)["hpc_runtime"]["probe"]
    if any(checks.get(key) != "passed" for key in ("dynamic_loader", "rocblas")):
        raise ValueError("the compute-node HPC preflight did not pass its required checks")
    if checks.get("visible_devices") != probe["devices"] or checks.get("fft_sizes") != probe["fft_sizes"]:
        raise ValueError("the compute-node HPC preflight used different DCU or FFT requirements")
    for source in scripts_to_bind():
        if sha256(source) != sha256(controls / source.name):
            raise ValueError("the staged HPC launch code differs from the skill")
    if script != render(workspace, cluster, controls, program, "run"):
        raise ValueError("the HPC Slurm script differs from the preflight launch binding")
    return load(workspace / ".onescience/onescience.json")["runtime"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--resolution", required=True)
    args = parser.parse_args()
    workspace = args.workspace.resolve(strict=True)
    cluster, controls, program = preparation(workspace, args.resolution)
    controls.mkdir(parents=True, exist_ok=True)
    for source in scripts_to_bind():
        shutil.copy2(source, controls / source.name)
    for action in ("probe", "run"):
        path = controls / (action + ".slurm")
        path.write_text(render(workspace, cluster, controls, program, action), encoding="utf-8")
        print(path)


if __name__ == "__main__":
    main()

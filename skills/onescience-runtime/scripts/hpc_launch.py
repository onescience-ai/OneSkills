"""Initialize a task-local HPC environment and check it on a Slurm compute node."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import resource
import re
import subprocess
import sys

from hpc_runtime import contains, digest, fingerprint, read, scoped, verify


def initialize(workspace, receipt, runtime):
    setup = receipt["environment"]
    package = scoped(workspace, receipt["install_dir"])
    roots = {"runtime": runtime, "package": package}
    library_dirs = []
    for entry in setup["library_dirs"]:
        group, relative = entry.split("/", 1)
        directory = scoped(roots[group], relative)
        if not directory.is_dir():
            raise ValueError(f"HPC library directory missing: {entry}")
        library_dirs.append(str(directory))
    environment = dict(os.environ)
    environment.update(setup["variables"])
    for name, relative in setup["runtime_paths"].items():
        path = runtime if relative == "." else scoped(runtime, relative)
        if not path.exists():
            raise ValueError(f"HPC runtime path missing: {relative}")
        environment[name] = str(path)
    environment["LD_LIBRARY_PATH"] = os.pathsep.join(library_dirs)
    environment["OMP_NUM_THREADS"] = environment.get("SLURM_CPUS_PER_TASK", "1")
    if setup.get("unlimited_stack"):
        _, maximum = resource.getrlimit(resource.RLIMIT_STACK)
        resource.setrlimit(resource.RLIMIT_STACK, (maximum, maximum))
    return environment


def hip_probe(spec):
    def check(status, action):
        if status:
            raise ValueError(f"{action} failed with status {status}")

    hip = ctypes.CDLL("libgalaxyhip.so.5")
    count = ctypes.c_int()
    check(hip.hipGetDeviceCount(ctypes.byref(count)), "hipGetDeviceCount")
    if count.value != spec["devices"]:
        raise ValueError(f"expected {spec['devices']} visible DCU, found {count.value}")
    check(hip.hipSetDevice(0), "hipSetDevice")
    blas = ctypes.CDLL("librocblas.so.4")
    handle = ctypes.c_void_p()
    check(blas.rocblas_create_handle(ctypes.byref(handle)), "rocblas_create_handle")
    fft = ctypes.CDLL("libhipfft.so.0")
    for size in spec["fft_sizes"]:
        plan = ctypes.c_void_p()
        # HIPFFT_Z2Z is double-precision complex-to-complex.
        check(fft.hipfftPlan3d(ctypes.byref(plan), size, size, size, 0x69), f"hipfftPlan3d({size})")
        check(fft.hipfftDestroy(plan), "hipfftDestroy")
    check(blas.rocblas_destroy_handle(handle), "rocblas_destroy_handle")
    return {"visible_devices": count.value, "rocblas": "passed", "fft_sizes": spec["fft_sizes"]}


def perform_probe(workspace, receipt, policy, exe, environment):
    if policy["write_root"] != str(workspace):
        raise ValueError("HPC probe workspace differs from its filesystem policy")
    allowed = [Path(path) for path in policy["read_only"]]
    hidden = [path for path in receipt["sources"].values()
              if not any(contains(root, Path(path)) for root in allowed)]
    subprocess.run([sys.executable, "-I", "-c",
                    "import os, sys; sys.exit(any(os.path.exists(p) for p in sys.argv[1:]))", *hidden],
                   check=True)
    traced = subprocess.run([exe], env={**environment, "LD_TRACE_LOADED_OBJECTS": "1"},
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True, check=False)
    if traced.returncode or "not found" in traced.stdout or "=>" not in traced.stdout:
        raise ValueError(f"HPC dynamic loader check failed:\n{traced.stdout}")
    for line in traced.stdout.splitlines():
        match = re.search(r"=> (/[^\s]+)", line)
        if match:
            resolved = Path(match[1]).resolve(strict=True)
            if not (any(contains(root, resolved) for root in (workspace, Path("/usr"), Path("/lib64"), Path("/lib")))):
                raise ValueError(f"HPC loader resolved outside the task or system runtime: {resolved}")
    kind = receipt["probe"]["kind"]
    if kind != "hip":
        raise ValueError(f"unsupported HPC node probe: {kind}")
    run = subprocess.run(
        [sys.executable, "-B", __file__, "--hip-check", json.dumps(receipt["probe"])],
        env=environment, check=True, universal_newlines=True, stdout=subprocess.PIPE,
    )
    return json.loads(run.stdout.splitlines()[-1])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", nargs="?", choices=("probe", "run"))
    parser.add_argument("--workspace", type=Path)
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--policy", type=Path)
    parser.add_argument("--hip-check")
    args = parser.parse_args()
    try:
        if args.hip_check:
            print(json.dumps(hip_probe(json.loads(args.hip_check))))
            return
        workspace = args.workspace.resolve(strict=True)
        receipt = read(args.receipt)["hpc_runtime"]
        policy = read(args.policy)
        if not os.environ.get("SLURM_JOB_ID") or not os.environ.get("SLURM_JOB_PARTITION"):
            raise ValueError("HPC verification requires a Slurm compute-node allocation")
        runtime = verify(workspace, receipt)
        exe = scoped(workspace, receipt["executable"])
        environment = initialize(workspace, receipt, runtime)
        if args.action == "run":
            os.execve(exe, [str(exe)], environment)
        evidence = perform_probe(workspace, receipt, policy, exe, environment)
        print(json.dumps({
            "hpc_runtime": {
                "status": "passed",
                "receipt_sha256": digest(args.receipt),
                "partition": os.environ["SLURM_JOB_PARTITION"],
                "job_id": os.environ["SLURM_JOB_ID"],
                "node": os.uname().nodename,
                "policy_sha256": fingerprint(policy),
                "checks": {**evidence, "dynamic_loader": "passed", "filesystem_isolation": "passed"},
            },
        }))
    except (OSError, ValueError, KeyError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"HPC {args.action or 'probe'} failed: {error}\n")


if __name__ == "__main__":
    main()

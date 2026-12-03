#!/usr/bin/env python3
"""Generate and submit relocatable DCU application scripts for Slurm."""

import argparse
import pathlib
import re
import shlex
import shutil
import subprocess
import sys

from adapters import load_adapter


def command(*args):
    return subprocess.run(args, text=True, capture_output=True, check=True).stdout


def topology(partition, dcus):
    rows = command("sinfo", "-h", "-o", "%P|%G|%c|%t").splitlines()
    matches = []
    for row in rows:
        fields = row.split("|")
        if len(fields) != 4:
            continue
        name, gres, cpu, state = fields
        name = name.rstrip("*")
        found = re.search(r"(?:^|,)dcu(?::[^:,()]+)?:([0-9]+)(?:\(|,|$)", gres)
        if (partition is None or name == partition) and found and state.rstrip("*") in ("idle", "mix", "alloc"):
            gpu_count = int(found.group(1))
            cpu_count = int(cpu)
            if gpu_count and cpu_count % gpu_count == 0 and dcus <= gpu_count:
                matches.append((name, cpu_count // gpu_count))
    if partition is None:
        # A site with multiple configurations requires an explicit partition.
        matches = list(dict.fromkeys(matches))
        if len(matches) != 1:
            raise ValueError("No unique available DCU topology; specify --partition (inspect sinfo -o '%P %G %c %t')")
    if not matches or len(set(matches)) != 1:
        raise ValueError("Partition has no consistent CPU/DCU topology or insufficient DCUs")
    return matches[0]


def check_dependencies(package, config, args, adapter):
    targets = (adapter.dependency_targets(package, config) if hasattr(adapter, "dependency_targets")
               else (package / "bin" / config.executable,))
    setup = "\n".join(("set -e", f"export {adapter.PACKAGE_ENV_VAR}={shlex.quote(str(package))}",
                       adapter.environment_lines(args, shlex.quote(str(package / "env.sh"))),
                       *(f"ldd {shlex.quote(str(target))}" for target in targets),
                       adapter.precheck_lines(args) if hasattr(adapter, "precheck_lines") else ""))
    result = subprocess.run(("bash", "-lc", setup), capture_output=True, text=True)
    if result.returncode:
        raise ValueError(f"module/environment/ldd precheck failed: {result.stderr.strip()}")
    missing = [line.strip() for line in result.stdout.splitlines() if "not found" in line]
    if missing:
        raise ValueError("missing shared libraries: " + "; ".join(missing))


def is_result(path, adapter):
    return adapter.is_result(path.name) or re.fullmatch(r"slurm-\d+\.out", path.name) is not None


def previous_job_id(case, explicit_id):
    names = {match.group(1) for entry in case.iterdir()
             if (match := re.fullmatch(r"slurm-(\d+)\.out", entry.name))}
    if explicit_id is not None:
        if len(names) == 1 and explicit_id not in names:
            raise ValueError("--previous-job-id conflicts with the existing Slurm log filename")
        return explicit_id
    if len(names) == 1:
        return names.pop()
    if len(names) > 1:
        raise ValueError("multiple old Slurm job IDs; specify --previous-job-id")

    identifiers = set()
    for entry in case.iterdir():
        if not entry.is_file() or not (entry.name == "OUTCAR" or entry.suffix in (".out", ".log")):
            continue
        with entry.open("rb") as stream:
            content = stream.read(131072).decode("utf-8", errors="ignore")
        identifiers.update(re.findall(r"\b(?:SLURM_JOB_ID|SLURM_JOBID|JobID|JobId)\s*[:=]\s*(\d+)\b",
                                      content))
    if len(identifiers) == 1:
        return identifiers.pop()
    if len(identifiers) > 1:
        raise ValueError("conflicting job IDs in old output; specify --previous-job-id")
    raise ValueError("old results have no identifiable Slurm job ID; specify --previous-job-id")


def backup_case(case, old_job_id, adapter):
    backup = case / f"run_{old_job_id}"
    backup.mkdir()
    entries = [entry for entry in case.iterdir()
               if entry != backup and not (entry.is_dir() and entry.name.startswith("run_"))]
    # Copy inputs and ancillary files first; move old results only after the snapshot succeeds.
    for entry in entries:
        if is_result(entry, adapter):
            continue
        target = backup / entry.name
        if entry.is_dir() and not entry.is_symlink():
            shutil.copytree(entry, target, symlinks=True)
        else:
            shutil.copy2(entry, target, follow_symlinks=False)
    for entry in entries:
        if is_result(entry, adapter):
            shutil.move(str(entry), str(backup / entry.name))
    return backup


def main():
    selector = argparse.ArgumentParser(add_help=False)
    selector.add_argument("--app", required=True)
    selected, _ = selector.parse_known_args()
    try:
        adapter = load_adapter(selected.app)
    except ValueError as exc:
        selector.error(str(exc))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=pathlib.Path)
    parser.add_argument("--app", choices=(selected.app,), required=True)
    parser.add_argument("--dcus", type=int, default=1)
    parser.add_argument("--partition")
    parser.add_argument("--modulepath", default="/work2/share/sghpc_sdk/modulefiles/")
    parser.add_argument("--case-dir", type=pathlib.Path, help="case directory; defaults to app's bundled case")
    parser.add_argument("--previous-job-id", help="ID of existing results when old logs do not identify the job")
    parser.add_argument("--script-name", help="output filename in the case directory")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="check modules and linked libraries without submitting")
    mode.add_argument("--submit", action="store_true")
    adapter.add_arguments(parser)
    args = parser.parse_args()
    package = args.package.resolve()
    if args.script_name is None:
        args.script_name = adapter.DEFAULT_SCRIPT_NAME
    if args.dcus < 1:
        parser.error("--dcus must be positive")
    if args.previous_job_id is not None and not args.previous_job_id.isdecimal():
        parser.error("--previous-job-id must be numeric")
    if pathlib.Path(args.script_name).name != args.script_name or not args.script_name.endswith(".slurm"):
        parser.error("--script-name must be a plain .slurm filename")
    try:
        config = adapter.configure(args, package)
    except ValueError as exc:
        parser.error(str(exc))
    targets = (adapter.dependency_targets(package, config) if hasattr(adapter, "dependency_targets")
               else (package / "bin" / config.executable,))
    if (not targets or any(not target.is_file() for target in targets) or
            (getattr(adapter, "ENV_SH_REQUIRED", True) and not (package / "env.sh").is_file())):
        parser.error("missing executable, dependency library or env.sh in package")
    case = config.case
    try:
        partition, cpu_per_dcu = topology(args.partition, args.dcus)
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        parser.error(str(exc))
    if args.check or args.submit:
        try:
            check_dependencies(package, config, args, adapter)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        print("Module and dynamic-library precheck passed (runtime still requires a DCU job)")

    script = case / args.script_name
    package_var = adapter.PACKAGE_ENV_VAR
    # Keep the actual package path out of the script so relocation still works.
    body = f'''#!/bin/bash
#SBATCH --job-name={args.app}-verify
#SBATCH --partition={partition}
#SBATCH --nodes=1
#SBATCH --ntasks={args.dcus}
#SBATCH --cpus-per-task={cpu_per_dcu}
#SBATCH --gres=dcu:{args.dcus}
#SBATCH --output=slurm-%j.out

set -euo pipefail
PACKAGE_DIR="${{{package_var}:?Submit with generate.py --submit to provide the package path}}"
{adapter.environment_lines(args, '"$PACKAGE_DIR/env.sh"')}
export OMP_NUM_THREADS="${{SLURM_CPUS_PER_TASK}}"
{adapter.runtime_lines()}
ulimit -s unlimited
{adapter.launch(args, config, cpu_per_dcu)}
'''
    if script.exists():
        if script.read_text(encoding="utf-8") != body:
            parser.error(f"refusing to overwrite modified script {script}")
        print(f"Reusing {script} ({args.dcus} DCU, {cpu_per_dcu} CPU/DCU, {partition})")
    else:
        script.write_text(body, encoding="utf-8")
        print(f"Generated {script} ({args.dcus} DCU, {cpu_per_dcu} CPU/DCU, {partition})")
    if args.submit:
        try:
            old_job_id = (previous_job_id(case, args.previous_job_id)
                          if any(is_result(entry, adapter) for entry in case.iterdir()) else None)
        except (OSError, ValueError) as exc:
            parser.error(str(exc))
        try:
            submitted = command("sbatch", "--hold", "--parsable", "--chdir", str(case),
                                f"--export=ALL,{package_var}={package}", str(script)).strip()
        except (OSError, subprocess.CalledProcessError) as exc:
            print(f"Submission failed in {case}: {exc}", file=sys.stderr)
            return 1
        job_id = submitted.split(";", 1)[0]
        if not job_id.isdecimal():
            print(f"Cannot parse held job ID from {submitted!r}; inspect the queue before retrying", file=sys.stderr)
            return 1
        try:
            if old_job_id is not None:
                backup = backup_case(case, old_job_id, adapter)
                print(f"Backed up job {old_job_id} to {backup}")
            command("scontrol", "release", job_id)
        except (Exception, KeyboardInterrupt) as exc:
            try:
                command("scancel", job_id)
            except (OSError, subprocess.CalledProcessError) as cancel_error:
                print(f"Failed to cancel held job {job_id}: {cancel_error}", file=sys.stderr)
            print(f"Job {job_id} not released; inspect {case} and its backup: {exc}", file=sys.stderr)
            return 1
        print(f"Submitted batch job {job_id}\nCase and work directory: {case}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

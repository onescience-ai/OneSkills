"""GPUMD static bundled case on one DCU."""

import pathlib
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "gpumd"
DEFAULT_SCRIPT_NAME = "gpumd-verify.slurm"
PACKAGE_ENV_VAR = "GPUMD_PACKAGE_DIR"


def add_arguments(parser):
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("GPUMD bundled validation supports one DCU")
    if args.case_dir:
        case = args.case_dir.resolve()
    else:
        source = package / "example"
        root = package.parent / (package.name + "-verify")
        stage_files(root, {
            "gpumd_static/run.in": source / "gpumd_static" / "run.in",
            "gpumd_static/model.xyz": source / "gpumd_static" / "model.xyz",
            "nep_train/nep.txt": source / "nep_train" / "nep.txt",
        })
        case = root / "gpumd_static"
    if not all((case / name).is_file() for name in ("run.in", "model.xyz")):
        raise ValueError(f"{case} requires run.in and model.xyz")
    return CaseConfig(case, "gpumd")


def environment_lines(args, env_path):
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}",
                      f"source {env_path}"))


def runtime_lines():
    return ""


def is_result(name):
    return name in ("gpumd-verify.log", "force.out", "thermo.out", "neighbor.out")


def launch(args, config, cpu_per_dcu):
    return 'srun --cpu-bind=cores "$PACKAGE_DIR/bin/gpumd" > gpumd-verify.log 2>&1'

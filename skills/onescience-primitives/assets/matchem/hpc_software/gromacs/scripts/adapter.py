"""GROMACS package variants, inputs and runtime policy."""

import pathlib
import shlex

from adapters import CaseConfig


APP_NAME = "gromacs"
DEFAULT_SCRIPT_NAME = "gromacs-verify.slurm"
PACKAGE_ENV_VAR = "GROMACS_PACKAGE_DIR"
OUTPUT_PREFIX = "gromacs-verify"


def add_arguments(parser):
    parser.add_argument("--variant", choices=("serial", "mpi"), required=True)
    parser.add_argument("--tpr", help=".tpr filename inside the case directory")
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")
    parser.add_argument("--dtk-cuda-lib-dir", type=pathlib.Path,
                        help="compatibility libraries; defaults to DTKROOT/cuda/cuda-12/targets/x86_64-linux/lib")


def configure(args, package):
    executable = "gmx_mpi" if args.variant == "mpi" else "gmx"
    case = (args.case_dir or package / "examples" / "benchBNC").resolve()
    if not case.is_dir():
        raise ValueError(f"missing GROMACS case directory: {case}")
    if args.tpr:
        if pathlib.Path(args.tpr).name != args.tpr or not args.tpr.endswith(".tpr"):
            raise ValueError("--tpr must be a .tpr filename inside the case directory")
        tpr = case / args.tpr
    else:
        candidates = list(case.glob("*.tpr"))
        if len(candidates) != 1:
            raise ValueError(f"{case} must contain exactly one .tpr; specify --tpr")
        tpr = candidates[0]
    if not tpr.is_file():
        raise ValueError(f"missing GROMACS input: {tpr}")
    if args.variant == "serial" and args.dcus != 1:
        raise ValueError("multiple DCUs require --variant mpi")
    return CaseConfig(case, executable, tpr)


def environment_lines(args, env_path):
    compat = (shlex.quote(str(args.dtk_cuda_lib_dir.resolve()))
              if args.dtk_cuda_lib_dir else
              '"${DTKROOT:?DTK module must set DTKROOT}/cuda/cuda-12/targets/x86_64-linux/lib"')
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" CPATH="${CPATH:-}"',
                      f"source {env_path}",
                      f"CUDA_COMPAT_LIB={compat}",
                      'test -f "$CUDA_COMPAT_LIB/libcudart.so.12"',
                      'test -f "$CUDA_COMPAT_LIB/libcufft.so.11"',
                      'export LD_LIBRARY_PATH="$CUDA_COMPAT_LIB:${LD_LIBRARY_PATH:-}"'))


def runtime_lines():
    return ""


def is_result(name):
    return (name.startswith(OUTPUT_PREFIX + ".")
            and name.endswith((".log", ".edr", ".trr", ".xtc", ".gro",
                               ".cpt", ".tng", ".xvg", ".pdb"))
            or name.startswith("#" + OUTPUT_PREFIX + ".") and name.endswith("#"))


def launch(args, config, cpu_per_dcu):
    binding = " --tres-bind=gres/dcu:per_task:1" if args.dcus > 1 else ""
    mpi = " --mpi=pmix" if args.variant == "mpi" else ""
    options = (f"mdrun -s {shlex.quote(config.input_file.name)} -deffnm {OUTPUT_PREFIX} "
               f"-nb gpu -ntomp {cpu_per_dcu} -pin off")
    if args.variant == "serial":
        options += " -ntmpi 1"
    return f'srun{mpi} --cpu-bind=cores{binding} "$PACKAGE_DIR/bin/{config.executable}" {options}'

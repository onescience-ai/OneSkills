"""Minimal single-DCU AMBER pmemd.hip_SPFP validation."""

import pathlib
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "amber"
DEFAULT_SCRIPT_NAME = "amber-verify.slurm"
PACKAGE_ENV_VAR = "AMBER_PACKAGE_DIR"
ENV_SH_REQUIRED = False
INPUTS = ("benchmark.in", "benchmark.top", "benchmark.rst")
OUTPUTS = ("amber-verify.mdout", "amber-verify.rst", "amber-verify.mdcrd",
           "amber-verify.mdinfo", "amber-verify.log")


def add_arguments(parser):
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")
    parser.add_argument("--dtk-cuda-lib-dir", type=pathlib.Path)
    parser.add_argument("--python", type=pathlib.Path,
                        help="optional isolated Python 3.10 for AmberTools Python workflows")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("AMBER pmemd.hip_SPFP smoke test supports one DCU")
    binary = package / "bin" / "pmemd.hip_SPFP"
    if not binary.is_file() or binary.is_symlink():
        raise ValueError(f"missing package-local AMBER binary: {binary}")
    if not (package / "amber.sh").is_file():
        raise ValueError(f"missing package-local amber.sh in {package}")
    if args.python and (not args.python.is_absolute() or not args.python.is_file()):
        raise ValueError("--python must be an existing absolute interpreter")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify")
    if case == package or package in case.parents:
        raise ValueError("use a case directory outside the software package")
    if not args.case_dir:
        source = package / "example" / "gb_ala3"
        stage_files(case, {name: source / name for name in INPUTS})
    if any(not (case / name).is_file() for name in INPUTS):
        raise ValueError(f"missing gb_ala3 input in {case}: {INPUTS}")
    return CaseConfig(case, "pmemd.hip_SPFP", case / "benchmark.in")


def environment_lines(args, env_path):
    compat = (shlex.quote(str(args.dtk_cuda_lib_dir.resolve())) if args.dtk_cuda_lib_dir else
              '"${DTKROOT:?DTK module must set DTKROOT}/cuda/cuda-12/targets/x86_64-linux/lib"')
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" PYTHONPATH="${PYTHONPATH:-}" PERL5LIB="${PERL5LIB:-}"',
                      'source "${AMBER_PACKAGE_DIR:?}/amber.sh"',
                      f"CUDA_COMPAT_LIB={compat}",
                      'test -f "$CUDA_COMPAT_LIB/libcudart.so.12"',
                      'export LD_LIBRARY_PATH="$CUDA_COMPAT_LIB:${LD_LIBRARY_PATH:-}"'))


def precheck_lines(args):
    if not args.python:
        return ""
    python = shlex.quote(str(args.python.resolve()))
    code = ("import sys, pathlib, os; "
            "assert sys.version_info[:2] == (3, 10); "
            "assert pathlib.Path(sys.prefix).resolve() not in (pathlib.Path('/usr'), pathlib.Path('/usr/local')); "
            "import parmed; root=pathlib.Path(parmed.__file__).resolve(); "
            "assert root.is_relative_to(pathlib.Path(sys.prefix).resolve()) or "
            "root.is_relative_to(pathlib.Path(os.environ['AMBERHOME']).resolve())")
    return f"{python} -c {shlex.quote(code)}"


def runtime_lines():
    return ""


def is_result(name):
    return name in OUTPUTS


def launch(args, config, cpu_per_dcu):
    return '''srun --cpu-bind=cores "$PACKAGE_DIR/bin/pmemd.hip_SPFP" -O \\
    -i benchmark.in -p benchmark.top -c benchmark.rst \\
    -o amber-verify.mdout -r amber-verify.rst -x amber-verify.mdcrd \\
    -inf amber-verify.mdinfo > amber-verify.log 2>&1
test -s amber-verify.mdout
test -s amber-verify.rst
grep -Eq 'NSTEP[[:space:]]*=[[:space:]]*20([[:space:]]|$)' amber-verify.mdout
grep -q 'Final Performance Info' amber-verify.mdout
if grep -Eiq '(error:|fatal error|segmentation fault)' amber-verify.mdout amber-verify.log; then
    echo "AMBER reported an error; inspect amber-verify.mdout and amber-verify.log" >&2
    exit 1
fi
echo AMBER_SMOKE_OK'''

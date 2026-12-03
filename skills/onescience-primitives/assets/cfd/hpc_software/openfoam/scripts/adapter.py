"""Minimal OpenFOAM cavity mesh and icoFoam validation."""

import pathlib
import re
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "openfoam"
DEFAULT_SCRIPT_NAME = "openfoam-verify.slurm"
PACKAGE_ENV_VAR = "OPENFOAM_PACKAGE_DIR"
INPUTS = ("0/U", "0/p", "constant/transportProperties", "system/blockMeshDict",
          "system/controlDict", "system/fvSchemes", "system/fvSolution")


def add_arguments(parser):
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("OpenFOAM cavity smoke test supports one DCU")
    binary = package / "OpenFOAM-v2112-Opt" / "platforms" / "linux64hipccDPInt32Opt" / "bin"
    if not (package / "env.sh").is_file() or any(not (binary / name).is_file()
                                                for name in ("blockMesh", "icoFoam")):
        raise ValueError("missing package-local OpenFOAM env.sh, blockMesh or icoFoam")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify")
    if case == package or package in case.parents:
        raise ValueError("use a dedicated case outside the software package")
    if not args.case_dir:
        source = package / "examples" / "cavity"
        stage_files(case, {name: source / name for name in INPUTS})
    if any(not (case / name).is_file() for name in INPUTS):
        raise ValueError(f"missing OpenFOAM cavity input in {case}")
    control = (case / "system" / "controlDict").read_text(encoding="utf-8")
    if not re.search(r"(?m)^\s*application\s+icoFoam\s*;", control):
        raise ValueError("cavity controlDict must use icoFoam")
    return CaseConfig(case, "icoFoam", case / "system" / "controlDict")


def dependency_targets(package, config):
    binary = package / "OpenFOAM-v2112-Opt" / "platforms" / "linux64hipccDPInt32Opt" / "bin"
    return (binary / "blockMesh", binary / "icoFoam")


def environment_lines(args, env_path):
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" CPATH="${CPATH:-}"',
                      'set +u',
                      'if source "${OPENFOAM_PACKAGE_DIR:?}/env.sh"; then',
                      '    set -u',
                      'else',
                      '    set -u',
                      '    echo "OpenFOAM environment failed to load" >&2',
                      '    exit 1',
                      'fi',
                      'test "${WM_PROJECT_DIR:?}" = "${OPENFOAM_PACKAGE_DIR:?}/OpenFOAM-v2112-Opt"'))


def precheck_lines(args):
    return '\n'.join(('test "$(command -v blockMesh)" = "${WM_PROJECT_DIR}/platforms/linux64hipccDPInt32Opt/bin/blockMesh"',
                      'test "$(command -v icoFoam)" = "${WM_PROJECT_DIR}/platforms/linux64hipccDPInt32Opt/bin/icoFoam"'))


def runtime_lines():
    return ""


def is_result(name):
    return (name in ("openfoam-verify.blockMesh.log", "openfoam-verify.icoFoam.log") or
            bool(re.fullmatch(r"\d+(?:\.\d+)?", name)) and name != "0")


def launch(args, config, cpu_per_dcu):
    return '''test "$(command -v blockMesh)" = "$WM_PROJECT_DIR/platforms/linux64hipccDPInt32Opt/bin/blockMesh"
test "$(command -v icoFoam)" = "$WM_PROJECT_DIR/platforms/linux64hipccDPInt32Opt/bin/icoFoam"
srun --cpu-bind=cores blockMesh -case "$PWD" > openfoam-verify.blockMesh.log 2>&1
test -s constant/polyMesh/points
grep -Eq '^End[[:space:]]*$' openfoam-verify.blockMesh.log
srun --cpu-bind=cores icoFoam -case "$PWD" > openfoam-verify.icoFoam.log 2>&1
test -s 0.05/U
test -s 0.05/p
grep -Eq '^End[[:space:]]*$' openfoam-verify.icoFoam.log
grep -Eq '^Time = 0\\.05[[:space:]]*$' openfoam-verify.icoFoam.log
if grep -Eiq '(FOAM FATAL|segmentation fault|error:)' openfoam-verify.blockMesh.log openfoam-verify.icoFoam.log; then
    echo "OpenFOAM reported an error" >&2
    exit 1
fi
echo OPENFOAM_SMOKE_OK'''

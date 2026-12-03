"""OpenMM wheel, HIP plugin and minimal single-DCU validation."""

import pathlib
import shlex

from adapters import CaseConfig


APP_NAME = "openmm"
DEFAULT_SCRIPT_NAME = "openmm-verify.slurm"
PACKAGE_ENV_VAR = "OPENMM_PACKAGE_DIR"
WHEEL = "openmm-8.3.1-cp310-cp310-linux_x86_64.whl"


def add_arguments(parser):
    parser.add_argument("--python", type=pathlib.Path, required=True,
                        help="absolute Python 3.10 interpreter with this package's wheel installed")
    parser.add_argument("--input-script", help="optional .py filename in --case-dir")
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("OpenMM minimal HIP validation requires exactly one DCU")
    if not args.python.is_absolute() or not args.python.is_file():
        raise ValueError("--python must be an existing absolute interpreter path")
    case = (args.case_dir or package / "examples").resolve()
    if not case.is_dir():
        raise ValueError(f"missing OpenMM case directory: {case}")
    if args.input_script:
        if pathlib.Path(args.input_script).name != args.input_script or not args.input_script.endswith(".py"):
            raise ValueError("--input-script must be a .py filename inside the case directory")
        if not (case / args.input_script).is_file():
            raise ValueError(f"missing OpenMM input script: {case / args.input_script}")
    elif not (case / "HelloArgon.cpp").is_file():
        raise ValueError("default case requires examples/HelloArgon.cpp; use --input-script for a custom case")
    if not (package / "dist" / WHEEL).is_file():
        raise ValueError(f"missing OpenMM wheel: {package / 'dist' / WHEEL}")
    return CaseConfig(case, "openmm", case / args.input_script if args.input_script else None)


def dependency_targets(package, config):
    return (package / "lib" / "libOpenMM.so", package / "lib" / "plugins" / "libOpenMMHIP.so")


def environment_lines(args, env_path):
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" CPATH="${CPATH:-}"',
                      f"source {env_path}",
                      'export OPENMM_PLUGIN_DIR="$PACKAGE_DIR/lib/plugins"'))


def precheck_lines(args):
    python = shlex.quote(str(args.python))
    return (f"{python} -c " + shlex.quote(
        "import sys, os, pathlib, zipfile, hashlib, openmm; "
        "assert sys.version_info[:2] == (3, 10); "
        "assert openmm.version.short_version == '8.3.1'; "
        "root=pathlib.Path(openmm.__file__).resolve().parent; "
        "assert root.is_relative_to(pathlib.Path(sys.prefix).resolve()); "
        f"wheel=zipfile.ZipFile(pathlib.Path(os.environ['OPENMM_PACKAGE_DIR'])/'dist'/'{WHEEL}'); "
        "assert all(hashlib.sha256((root/name).read_bytes()).digest() == "
        "hashlib.sha256(wheel.read('openmm/'+name)).digest() "
        "for name in ('openmm.py','_openmm.cpython-310-x86_64-linux-gnu.so')); "
        "wheel.close(); "
        "assert 'HIP' in [openmm.Platform.getPlatform(i).getName() "
        "for i in range(openmm.Platform.getNumPlatforms())]"))


def runtime_lines():
    return ""


def is_result(name):
    return name == "openmm-verify.log"


def launch(args, config, cpu_per_dcu):
    python = shlex.quote(str(args.python))
    if config.input_file:
        invocation = f"{python} {shlex.quote(config.input_file.name)}"
    else:
        # Mirrors the bundled three-argon HelloArgon example, but runs only ten steps.
        code = ("import math; import openmm as mm; from openmm import unit; "
                "system=mm.System(); force=mm.NonbondedForce(); system.addForce(force); "
                "[(system.addParticle(39.95), force.addParticle(0, 0.335, 0.996)) for _ in range(3)]; "
                "integrator=mm.VerletIntegrator(0.004); "
                "context=mm.Context(system, integrator, mm.Platform.getPlatformByName('HIP')); "
                "context.setPositions([(0,0,0),(0.5,0,0),(1,0,0)]*unit.nanometer); "
                "integrator.step(10); "
                "energy=context.getState(getEnergy=True).getPotentialEnergy().value_in_unit(unit.kilojoule_per_mole); "
                "assert math.isfinite(energy); print('OPENMM_HIP_VERIFY_OK', energy)")
        invocation = f"{python} -c {shlex.quote(code)}"
    return f"srun --cpu-bind=cores {invocation} > openmm-verify.log 2>&1"

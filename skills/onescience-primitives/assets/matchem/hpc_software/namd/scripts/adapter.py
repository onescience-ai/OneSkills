"""NAMD root binary and isolated short apoa1 validation."""

import pathlib
import re
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "namd"
DEFAULT_SCRIPT_NAME = "namd-verify-mpi.slurm"
PACKAGE_ENV_VAR = "NAMD_PACKAGE_DIR"
ENV_SH_REQUIRED = False
INPUTS = ("apoa1.pdb", "apoa1.psf", "par_all22_prot_lipid.xplor", "par_all22_popc.xplor")


def add_arguments(parser):
    parser.add_argument("--config", default="namd-verify.namd")
    parser.add_argument("--mpi-module", default="mpi/openmpi/openmpi-4.0.5-gcc7.3.1")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("NAMD bundled validation supports one DCU")
    if pathlib.Path(args.config).name != args.config or not args.config.endswith(".namd"):
        raise ValueError("--config must be a .namd filename in the case directory")
    if args.case_dir:
        case = args.case_dir.resolve()
    else:
        source = package / "examples" / "apoa1"
        case = package.parent / (package.name + "-verify")
        stage_files(case, {name: source / name for name in INPUTS})
        original = source / "apoa1.namd"
        if not original.is_file():
            raise ValueError(f"missing bundled NAMD config: {original}")
        short = original.read_text(encoding="utf-8") + "\nnumsteps 10\noutputname namd-verify\n"
        target = case / "namd-verify.namd"
        if target.exists() and target.read_text(encoding="utf-8") != short:
            raise ValueError(f"refusing to overwrite case input: {target}")
        if not target.exists():
            target.write_text(short, encoding="utf-8")
    config = case / args.config
    if not config.is_file():
        raise ValueError(f"missing NAMD configuration: {config}")
    if args.case_dir:
        outputs = re.findall(r"^\s*outputname\s+(\S+)", config.read_text(encoding="utf-8"), re.M)
        if not outputs or outputs[-1] != "namd-verify":
            raise ValueError("custom NAMD config must set outputname namd-verify")
    return CaseConfig(case, "namd2", config)


def dependency_targets(package, config):
    return (package / "namd2",)


def environment_lines(args, env_path):
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}"))


def precheck_lines(args):
    return "command -v mpirun >/dev/null"


def runtime_lines():
    return ""


def is_result(name):
    return (name == "namd-verify.log" or
            name.startswith("namd-verify.") and name.endswith(
                (".coor", ".vel", ".xsc", ".dcd", ".xst", ".xst.gz")))


def launch(args, config, cpu_per_dcu):
    workers = max(1, cpu_per_dcu - 1)
    return (f'mpirun -np 1 "$PACKAGE_DIR/namd2" {shlex.quote(config.input_file.name)} '
            f'++ppn {workers} +setcpuaffinity +devices 0 > namd-verify.log 2>&1')

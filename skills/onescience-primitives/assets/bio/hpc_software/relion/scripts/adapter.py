"""RELION bundled image-processing smoke test (not a GPU workflow)."""

import pathlib
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "relion"
DEFAULT_SCRIPT_NAME = "relion-verify.slurm"
PACKAGE_ENV_VAR = "RELION_PACKAGE_DIR"


def add_arguments(parser):
    parser.add_argument("--image", default="class_averages.mrcs")
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("RELION bundled smoke test supports one DCU allocation")
    if pathlib.Path(args.image).name != args.image or not args.image.endswith((".mrc", ".mrcs")):
        raise ValueError("--image must be a .mrc or .mrcs filename in the case directory")
    if args.case_dir:
        case = args.case_dir.resolve()
    else:
        case = package.parent / (package.name + "-verify")
        stage_files(case, {args.image: package / "examples" / "Select" / "job009" / args.image})
    image = case / args.image
    if not image.is_file() or image.stat().st_size < 1024:
        raise ValueError(f"missing or empty RELION image: {image}")
    return CaseConfig(case, "relion_image_handler", image)


def environment_lines(args, env_path):
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"',
                      f"source {env_path}"))


def runtime_lines():
    return ""


def is_result(name):
    return name in ("relion-verify.mrcs", "relion-verify.log")


def launch(args, config, cpu_per_dcu):
    return (f'srun --cpu-bind=cores "$PACKAGE_DIR/bin/relion_image_handler" '
            f'--i {shlex.quote(config.input_file.name)} --o relion-verify.mrcs '
            '--multiply_constant 1 > relion-verify.log 2>&1')

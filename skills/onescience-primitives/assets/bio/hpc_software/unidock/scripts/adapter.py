"""Single-ligand Uni-Dock Vina smoke test on one DCU."""

import pathlib
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "unidock"
DEFAULT_SCRIPT_NAME = "unidock-verify.slurm"
PACKAGE_ENV_VAR = "UNIDOCK_PACKAGE_DIR"
RECEPTOR = "1a30_protein.pdbqt"
LIGAND = "1a30_ligand.sdf"
RESULT = "1a30_ligand_out.sdf"


def add_arguments(parser):
    parser.add_argument("--scoring", choices=("vina", "vinardo"), default="vina")
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")
    parser.add_argument("--dtk-cuda-lib-dir", type=pathlib.Path)


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("Uni-Dock minimal screening supports one DCU")
    if not (package / "bin" / "unidock").is_file():
        raise ValueError("missing package-local bin/unidock")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify")
    if case == package or package in case.parents:
        raise ValueError("use a dedicated case outside the software package")
    if not args.case_dir:
        source = package / "examples" / "1a30_SDF"
        stage_files(case, {name: source / name for name in (RECEPTOR, LIGAND)})
    if any(not (case / name).is_file() for name in (RECEPTOR, LIGAND)):
        raise ValueError(f"missing SDF smoke-test input in {case}")
    return CaseConfig(case, "unidock", case / LIGAND)


def environment_lines(args, env_path):
    compat = (shlex.quote(str(args.dtk_cuda_lib_dir.resolve())) if args.dtk_cuda_lib_dir else
              '"${DTKROOT:?DTK module must set DTKROOT}/cuda/cuda-12/targets/x86_64-linux/lib"')
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"',
                      f"source {env_path}",
                      f"CUDA_COMPAT_LIB={compat}",
                      'test -f "$CUDA_COMPAT_LIB/libcudart.so.12"',
                      'export LD_LIBRARY_PATH="$CUDA_COMPAT_LIB:${LD_LIBRARY_PATH:-}"'))


def runtime_lines():
    return ""


def is_result(name):
    return name in (RESULT, "unidock-verify.log")


def launch(args, config, cpu_per_dcu):
    return f'''srun --cpu-bind=cores "$PACKAGE_DIR/bin/unidock" \\
    --receptor {RECEPTOR} --gpu_batch {LIGAND} --dir "$PWD" \\
    --center_x 8.729 --center_y 25.62 --center_z 4.682 \\
    --size_x 19.12 --size_y 16.56 --size_z 18.65 \\
    --scoring {args.scoring} --search_mode fast --num_modes 1 --seed 181129 \\
    > unidock-verify.log 2>&1
test -s {RESULT}
score=$(awk '/^> <Uni-Dock RESULT>/ {{
    if (getline && /^ENERGY=/) {{
        sub(/^ENERGY=[[:space:]]*/, "")
        if (match($0, /^[-+]?[0-9]+(\\.[0-9]+)?([[:space:]]|$)/)) {{
            print $1
            exit
        }}
    }}
}}' {RESULT})
test -n "$score"
awk -v score="$score" 'BEGIN {{ exit !(score >= -20 && score <= -1) }}'
if grep -Eiq '(error:|fatal error|segmentation fault)' unidock-verify.log; then
    echo "Uni-Dock reported an error" >&2
    exit 1
fi
echo UNIDOCK_SMOKE_OK score="$score"'''

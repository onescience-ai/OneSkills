"""Single-DCU BWA-GASAL2 alignment using bundled indexed reads."""

import pathlib
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "bwa"
DEFAULT_SCRIPT_NAME = "bwa-verify.slurm"
PACKAGE_ENV_VAR = "BWA_PACKAGE_DIR"
INDEX_SUFFIXES = (".amb", ".ann", ".bwt", ".pac", ".sa")


def add_arguments(parser):
    parser.add_argument("--reference", default="target_batch.fasta")
    parser.add_argument("--reads", default="SRR949537_10000.fastq")
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")
    parser.add_argument("--dtk-cuda-lib-dir", type=pathlib.Path)


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("BWA-GASAL2 validation supports one DCU")
    for name in (args.reference, args.reads):
        if pathlib.Path(name).name != name:
            raise ValueError("--reference and --reads must be filenames inside the case directory")
    if args.case_dir:
        case = args.case_dir.resolve()
    else:
        source = package / "examples"
        case = package.parent / (package.name + "-verify")
        stage_files(case, {name: source / name for name in
                           (args.reference, args.reads, *(args.reference + suffix for suffix in INDEX_SUFFIXES))})
    reference = case / args.reference
    reads = case / args.reads
    if not reference.is_file() or not reads.is_file() or any(
            not (case / (args.reference + suffix)).is_file() for suffix in INDEX_SUFFIXES):
        raise ValueError(f"missing BWA reference index or reads in {case}")
    with reads.open(encoding="utf-8") as stream:
        header, sequence, separator, quality = (stream.readline().strip() for _ in range(4))
    if not (header.startswith("@") and sequence and separator.startswith("+")
            and len(sequence) == len(quality)):
        raise ValueError(f"invalid first FASTQ record in {reads}")
    return CaseConfig(case, "bwa-gasal2", reads)


def environment_lines(args, env_path):
    compat = (shlex.quote(str(args.dtk_cuda_lib_dir.resolve())) if args.dtk_cuda_lib_dir else
              '"${DTKROOT:?DTK module must set DTKROOT}/cuda/cuda-12/targets/x86_64-linux/lib"')
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(args.mpi_module)}",
                      f"module load {shlex.quote(args.dtk_module)}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}" CPATH="${CPATH:-}"',
                      f"source {env_path}", f"CUDA_COMPAT_LIB={compat}",
                      'test -f "$CUDA_COMPAT_LIB/libcudart.so.12"',
                      'export LD_LIBRARY_PATH="$CUDA_COMPAT_LIB:${LD_LIBRARY_PATH:-}"'))


def runtime_lines():
    return ""


def is_result(name):
    return name in ("bwa-verify.sam", "bwa-verify.log", "bwa-verify-time.txt")


def launch(args, config, cpu_per_dcu):
    with config.input_file.open(encoding="utf-8") as stream:
        stream.readline()
        read_length = len(stream.readline().strip())
    return (f'srun --cpu-bind=cores "$PACKAGE_DIR/bin/bwa-gasal2" gase_aln '
            f'-t {cpu_per_dcu} -l {read_length} -f bwa-verify-time.txt '
            f'{shlex.quote(args.reference)} {shlex.quote(args.reads)} '
            '> bwa-verify.sam 2> bwa-verify.log')

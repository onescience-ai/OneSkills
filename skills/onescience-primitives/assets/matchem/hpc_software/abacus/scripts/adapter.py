"""PW or LCAO ABACUS validation using the shared single-DCU Slurm core."""

import os
import pathlib
import re
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "abacus"
DEFAULT_SCRIPT_NAME = "abacus-verify.slurm"
PACKAGE_ENV_VAR = "ABACUS_PACKAGE_DIR"
PP_FILES = ("Si.pz-vbc.UPF", "Si_lda_8.0au_50Ry_2s2p1d")
SITE_PP_ORB = pathlib.Path("/public/home/hpc_test01/jcl/HPC_APPS/abacus-develop-3.9.0.27/tests/PP_ORB")


def add_arguments(parser):
    parser.add_argument("--basis", choices=("pw", "lcao"), required=True)
    parser.add_argument("--mpi-module", default="sghpc-mpi/26.10-gcc")
    parser.add_argument("--dtk-module", default="compiler/dtk/26.04")
    parser.add_argument("--dtk-cuda-lib-dir", type=pathlib.Path)
    parser.add_argument("--fftw-lib-dir", type=pathlib.Path)
    parser.add_argument("--openblas-lib-dir", type=pathlib.Path)
    parser.add_argument("--pp-orb-dir", type=pathlib.Path)


def _pp_source(args, package):
    explicit = (args.pp_orb_dir or
                (pathlib.Path(os.environ["ABACUS_PP_ORB_DIR"]) if os.environ.get("ABACUS_PP_ORB_DIR") else None))
    if explicit is not None:
        if all((explicit / name).is_file() for name in PP_FILES):
            return explicit
        raise ValueError(f"incomplete LCAO assets in selected directory: {explicit}")
    choices = (SITE_PP_ORB, package / "dependencies" / "PP_ORB")
    for path in choices:
        if all((path / name).is_file() for name in PP_FILES):
            return path
    raise ValueError("missing LCAO Si pseudopotential/orbital; run scripts/prepare_dependencies.py PACKAGE_DIR")


def _stage_lcao(case, source, pp_orb):
    raw = (source / "INPUT").read_text(encoding="utf-8")
    for key in ("pseudo_dir", "orbital_dir"):
        raw, count = re.subn(rf"(?m)^{key}[ \t]+[^\n]+", f"{key} ./PP_ORB", raw)
        if count != 1:
            raise ValueError(f"expected exactly one {key} in LCAO input")
    target = case / "INPUT"
    if target.exists() and (not target.is_file() or target.read_text(encoding="utf-8") != raw):
        raise ValueError(f"refusing to overwrite case input: {target}")
    stage_files(case, {name: source / name for name in ("STRU", "KPT")})
    stage_files(case, {"PP_ORB/" + name: pp_orb / name for name in PP_FILES})
    if not target.exists():
        target.write_text(raw, encoding="utf-8")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("ABACUS PW/LCAO smoke test supports one DCU per job")
    if not (package / "bin" / "abacus_2g").is_file():
        raise ValueError("missing package-local bin/abacus_2g")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify") / args.basis
    if case == package or package in case.parents:
        raise ValueError("use an independent case directory outside the package")
    if not args.case_dir:
        source = package / "examples" / ("si16_pw" if args.basis == "pw" else "lcao_Si2")
        if args.basis == "pw":
            stage_files(case, {name: source / name for name in ("INPUT", "STRU", "KPT")})
            stage_files(case, {"PP_ORB/Si_ONCV_PBE-1.0.upf": source / "Si_ONCV_PBE-1.0.upf"})
        else:
            _stage_lcao(case, source, _pp_source(args, package))
    for name in ("INPUT", "STRU", "KPT"):
        if not (case / name).is_file():
            raise ValueError(f"missing ABACUS {name} in {case}")
    if args.basis == "pw" and not (case / "PP_ORB" / "Si_ONCV_PBE-1.0.upf").is_file():
        raise ValueError(f"missing PW pseudopotential in {case}")
    if args.basis == "lcao" and not all((case / "PP_ORB" / name).is_file() for name in PP_FILES):
        raise ValueError(f"missing LCAO pseudopotential/orbital in {case}")
    return CaseConfig(case, "abacus_2g", case / "INPUT")


def environment_lines(args, env_path):
    compat = (shlex.quote(str(args.dtk_cuda_lib_dir.resolve())) if args.dtk_cuda_lib_dir else
              '"${DTKROOT:?DTK module must set DTKROOT}/cuda/cuda-12/targets/x86_64-linux/lib"')
    lines = [f"module use {shlex.quote(args.modulepath)}",
             f"module load {shlex.quote(args.mpi_module)}",
             f"module load {shlex.quote(args.dtk_module)}",
             'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"',
             f"source {env_path}",
             f"CUDA_COMPAT_LIB={compat}",
             'test -f "$CUDA_COMPAT_LIB/libcudart.so.12"',
             'export LD_LIBRARY_PATH="$CUDA_COMPAT_LIB:${LD_LIBRARY_PATH:-}"']
    for option, soname in ((args.fftw_lib_dir, "libfftw3.so.3"),
                           (args.openblas_lib_dir, "libopenblas.so.0")):
        if option:
            directory = shlex.quote(str(option.resolve()))
            lines += [f"test -f {directory}/{soname}",
                      f'export LD_LIBRARY_PATH={directory}:"${{LD_LIBRARY_PATH:-}}"']
    for name, missing, sonames in (
        ("fftw-3.3.10", r"libfftw3(_omp)?\.so\.3 => not found",
         ("libfftw3.so.3", "libfftw3_omp.so.3")),
        ("OpenBLAS-0.3.21", "libopenblas.so.0 => not found", ("libopenblas.so.0",)),
    ):
        directory = f'"${{ABACUS_PACKAGE_DIR:?}}/dependencies/{name}/lib"'
        lines.append(f'if ldd "${{ABACUS_PACKAGE_DIR:?}}/bin/abacus_2g" | grep -Eq {shlex.quote(missing)}; then')
        lines.append(f"    LOCAL_LIB={directory}")
        lines.extend(f'    test -f "$LOCAL_LIB/{soname}"' for soname in sonames)
        lines.append('    export LD_LIBRARY_PATH="$LOCAL_LIB:${LD_LIBRARY_PATH:-}"')
        lines.append('fi')
    return "\n".join(lines)


def runtime_lines():
    return ""


def is_result(name):
    return name in ("OUT.autotest", "OUT.ABACUS", "abacus-verify.log", "time.json")


def launch(args, config, cpu_per_dcu):
    output = "OUT.autotest" if args.basis == "pw" else "OUT.ABACUS"
    return (f'srun --cpu-bind=cores "$PACKAGE_DIR/bin/abacus_2g" > abacus-verify.log 2>&1\n'
            f'test -s {output}/running_scf.log\n'
            f"grep -q 'Total  Time  :' {output}/running_scf.log\n"
            f"grep -q 'E_KohnSham' {output}/running_scf.log\n"
            f"grep -q '#SCF IS CONVERGED#' {output}/running_scf.log\n"
            f"if grep -Eiq '(error:|fatal error|segmentation fault)' abacus-verify.log {output}/warning.log; then\n"
            '    echo "ABACUS reported an error" >&2\n    exit 1\nfi\n'
            f'echo ABACUS_{args.basis.upper()}_SMOKE_OK')

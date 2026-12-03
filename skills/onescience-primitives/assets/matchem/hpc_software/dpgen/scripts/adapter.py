"""Prepare an ABACUS Al task with DP-GEN without launching external solvers."""

import json
import pathlib
import shlex

from adapters import CaseConfig, stage_files


APP_NAME = "dpgen"
DEFAULT_SCRIPT_NAME = "dpgen-verify.slurm"
PACKAGE_ENV_VAR = "DPGEN_PACKAGE_DIR"
ENV_SH_REQUIRED = False
WHEEL = "dpgen-0.14.0-py3-none-any.whl"
INPUTS = ("init.json", "Al.STRU", "INPUT.rlx", "Al_ONCV_PBE-1.0.upf")
OUTPUT = "Al.STRU.02x01x01"


def add_arguments(parser):
    parser.add_argument("--python", type=pathlib.Path, required=True,
                        help="absolute Python interpreter with this package's wheel installed in isolation")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("DP-GEN minimal setup uses one Slurm task")
    if not args.python.is_absolute() or not args.python.is_file():
        raise ValueError("--python must point to an existing absolute isolated interpreter")
    if not (args.python.parent / "dpgen").is_file():
        raise ValueError("missing DP-GEN console entry point next to --python")
    if not (package / "dist" / WHEEL).is_file():
        raise ValueError("missing bundled DP-GEN wheel")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify")
    if case == package or package in case.parents:
        raise ValueError("use a dedicated case outside the package")
    if not args.case_dir:
        source = package / "examples" / "init" / "abacus" / "fcc-Al-pw"
        stage_files(case, {name: source / name for name in INPUTS})
    if any(not (case / name).is_file() for name in INPUTS):
        raise ValueError("missing bundled ABACUS Al setup input in case")
    config = json.loads((case / "init.json").read_text(encoding="utf-8"))
    if (config.get("init_fp_style") != "ABACUS" or config.get("from_poscar_path") != "./Al.STRU"
            or config.get("potcars") != ["Al_ONCV_PBE-1.0.upf"]
            or config.get("relax_incar") != "INPUT.rlx" or config.get("super_cell") != [2, 1, 1]):
        raise ValueError("selected case differs from the bundled Al setup; refusing to guess inputs")
    config["stages"] = [1]
    smoke = case / "smoke.json"
    content = json.dumps(config, indent=2) + "\n"
    if smoke.exists() and smoke.read_text(encoding="utf-8") != content:
        raise ValueError(f"refusing to overwrite modified smoke input: {smoke}")
    if not smoke.exists():
        smoke.write_text(content, encoding="utf-8")
    return CaseConfig(case, str(args.python), smoke)


def environment_lines(args, env_path):
    return f"module use {shlex.quote(args.modulepath)}"


def precheck_lines(args):
    python = shlex.quote(str(args.python))
    code = ("import hashlib,importlib.metadata as meta,pathlib,sys,zipfile,os,dpgen,dpdata,pymatgen; "
            "root=pathlib.Path(sys.prefix).resolve(); "
            "assert root!=pathlib.Path(sys.base_prefix).resolve() or (root/'conda-meta').is_dir(), 'isolated Python required'; "
            "assert pathlib.Path(dpgen.__file__).resolve().is_relative_to(root), 'DP-GEN not in environment'; "
            "assert meta.version('dpgen')=='0.14.0', 'unexpected DP-GEN version'; "
            f"wheel=zipfile.ZipFile(pathlib.Path(os.environ['DPGEN_PACKAGE_DIR'])/'dist'/'{WHEEL}'); "
            "assert all(hashlib.sha256((pathlib.Path(dpgen.__file__).resolve().parent/name).read_bytes()).digest()=="
            "hashlib.sha256(wheel.read('dpgen/'+name)).digest() "
            "for name in ('__init__.py','data/gen.py')); wheel.close()")
    return f"{python} -c {shlex.quote(code)}"


def runtime_lines():
    return ""


def is_result(name):
    return name in (OUTPUT, "dpgen-verify.log")


def launch(args, config, cpu_per_dcu):
    dpgen = shlex.quote(str(args.python.parent / "dpgen"))
    return (f"srun --cpu-bind=cores {dpgen} init_bulk smoke.json > dpgen-verify.log 2>&1\n"
            f"test -s {OUTPUT}/00.place_ele/STRU\n"
            f"test -s {OUTPUT}/00.place_ele/INPUT\n"
            f"test -s {OUTPUT}/00.place_ele/sys-0008/Al_ONCV_PBE-1.0.upf\n"
            f"test -s {OUTPUT}/param.json\n"
            "grep -q 'Current stage is 1' dpgen-verify.log\n"
            "echo DPGEN_SMOKE_OK")

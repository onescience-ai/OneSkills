"""Two-step DeepMD-kit PyTorch training using bundled water assets."""

import json
import pathlib
import shlex

from adapters import CaseConfig, stage_files
from das_profiles import get_profile


APP_NAME = "deepmdkit"
DEFAULT_SCRIPT_NAME = "deepmdkit-verify.slurm"
PACKAGE_ENV_VAR = "DEEPMDKIT_PACKAGE_DIR"
ENV_SH_REQUIRED = False
WHEEL = "deepmd_kit-3.2.1.dev38+gd9decb7f9.d20261116-py37-none-linux_x86_64.whl"
INPUT = "input_torch.json"
DATA = ("type.raw", "type_map.raw", "set.000/box.npy", "set.000/coord.npy",
        "set.000/energy.npy", "set.000/force.npy")


def add_arguments(parser):
    parser.add_argument("--python", required=True, type=pathlib.Path,
                        help="absolute interpreter in an isolated environment containing this wheel and DAS torch")
    parser.add_argument("--das-profile", default="dtk2604")


def configure(args, package):
    if args.dcus != 1:
        raise ValueError("DeepMD-kit one-frame GPU smoke test needs one DCU")
    if not args.python.is_absolute() or not args.python.is_file():
        raise ValueError("--python must be an existing absolute interpreter")
    get_profile(args.das_profile)
    if not (package / "dist" / WHEEL).is_file():
        raise ValueError("missing bundled DeepMD-kit wheel")
    case = args.case_dir.resolve() if args.case_dir else package.parent / (package.name + "-verify")
    if case == package or package in case.parents:
        raise ValueError("use a dedicated case outside the software package")
    source = package / "examples" / "water"
    if not args.case_dir:
        sources = {INPUT: source / "se_e2_a" / INPUT}
        sources.update({"data/" + name: source / "data" / "data_0" / name for name in DATA})
        stage_files(case, sources)
    if any(not (case / name).is_file() for name in (INPUT, *("data/" + name for name in DATA))):
        raise ValueError("missing water training input or data_0 in case")
    settings = json.loads((case / INPUT).read_text(encoding="utf-8"))
    training = settings["training"]
    training["training_data"]["systems"] = "data"
    training["validation_data"]["systems"] = "data"
    training["numb_steps"] = 2
    training["disp_freq"] = 1
    training["save_freq"] = 1
    training["stat_file"] = "smoke-stat.hdf5"
    smoke = case / "smoke.json"
    content = json.dumps(settings, indent=2) + "\n"
    if smoke.exists() and smoke.read_text(encoding="utf-8") != content:
        raise ValueError(f"refusing to overwrite modified smoke input: {smoke}")
    if not smoke.exists():
        smoke.write_text(content, encoding="utf-8")
    return CaseConfig(case, str(args.python), smoke)


def environment_lines(args, env_path):
    profile = get_profile(args.das_profile)
    return "\n".join((f"module use {shlex.quote(args.modulepath)}",
                      f"module load {shlex.quote(profile['mpi_module'])}",
                      f"module load {shlex.quote(profile['dtk_module'])}",
                      'export LD_LIBRARY_PATH="${LD_LIBRARY_PATH:-}"',
                      *(f'export LD_LIBRARY_PATH="${{DTKROOT:?DTKROOT required}}/{path}:$LD_LIBRARY_PATH"'
                        for path in profile["extra_lib_dirs"]),
                      'export DP_BACKEND=pytorch'))


def precheck_lines(args):
    profile = get_profile(args.das_profile)
    python = shlex.quote(str(args.python))
    code = ("import hashlib,importlib.metadata as meta,pathlib,sys,torch,deepmd,triton,zipfile; "
            "root=pathlib.Path(sys.prefix).resolve(); "
            "assert root!=pathlib.Path(sys.base_prefix).resolve() or 'conda-meta' in [p.name for p in root.iterdir()], 'isolated Python required'; "
            "assert pathlib.Path(deepmd.__file__).resolve().is_relative_to(root), 'DeepMD not in environment'; "
            f"assert meta.version('deepmd-kit')=='3.2.1.dev38+gd9decb7f9.d20261116'; "
            f"assert meta.version('torch') in {profile['torch_versions']!r}, 'DAS torch/DTK mismatch'; "
            f"assert meta.version('triton') in {profile['torch_triton']!r}[meta.version('torch')], 'DAS Triton/Torch mismatch'; "
            "assert triton.runtime.driver, 'Triton runtime not loaded'; "
            "assert torch.version.hip, 'DAS torch lacks HIP'; "
            f"wheel=zipfile.ZipFile(pathlib.Path(__import__('os').environ['DEEPMDKIT_PACKAGE_DIR'])/'dist'/'{WHEEL}'); "
            "assert all(hashlib.sha256((pathlib.Path(deepmd.__file__).resolve().parent/name).read_bytes()).digest()=="
            "hashlib.sha256(wheel.read('deepmd/'+name)).digest() "
            "for name in ('__init__.py','lib/libdeepmd_op_pt.so')); wheel.close()")
    return f"{python} -c {shlex.quote(code)}"


def runtime_lines():
    return ""


def is_result(name):
    return name in ("deepmdkit-verify.log", "lcurve.out", "out.json", "smoke-stat.hdf5") or name.startswith("model.ckpt")


def launch(args, config, cpu_per_dcu):
    python = shlex.quote(str(args.python))
    gpu_check = shlex.quote("import torch; assert torch.cuda.is_available(), 'no DCU'; "
                              "x=torch.tensor([2.0],device='cuda'); assert x.square().item()==4.0; "
                              "print('DEEPMDKIT_DCU_OK',torch.cuda.get_device_name(0))")
    return (f"srun --cpu-bind=cores {python} -c {gpu_check} > deepmdkit-verify.log 2>&1\n"
            f"srun --cpu-bind=cores {python} -m deepmd train smoke.json "
            ">> deepmdkit-verify.log 2>&1\n"
            "test -s lcurve.out\n"
            "test -s model.ckpt.pt\n"
            "grep -q DEEPMDKIT_DCU_OK deepmdkit-verify.log\n"
            "echo DEEPMDKIT_SMOKE_OK")

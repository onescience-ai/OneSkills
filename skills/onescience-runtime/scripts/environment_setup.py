"""Return the verified Bash initialization for an Overlay task."""

import argparse
import json
from pathlib import Path
import re
import shlex
import sys


def overlay_setup(task_dir):
    scripts = Path(__file__).resolve().parents[2] / "onescience-installer" / "scripts"
    if str(scripts) not in sys.path:
        sys.path.insert(0, str(scripts))
    from task_environment import read_runsite_snapshot, runsite_helpers, verify_environment

    site = runsite_helpers()
    snapshot = read_runsite_snapshot(site, task_dir)
    verified = verify_environment(site, task_dir, runsite_snapshot=snapshot)
    return render_overlay_setup(snapshot[3]["runtime"], verified["execution_target"])


def render_overlay_setup(runtime, target, *, check_python=True, deferred_modules=None):
    environment = runtime["environment"]
    if environment.get("mode") != "overlay":
        raise ValueError("the task has no verified Overlay binding")
    from environment_mode import overlay_initialization, overlay_module_setup

    binding = runtime["overlay"]
    python = binding["python"]
    code = "import os, sys; print(os.path.abspath(sys.executable))"
    python_check = shlex.join(["python", "-B", "-c", code])
    setup = ["set -e", *overlay_module_setup(target), overlay_initialization(environment, binding)]
    if check_python:
        setup.append(f'[ "$({python_check})" = {shlex.quote(python)} ] || exit 1')
    if deferred_modules is None:
        deferred_modules = [item["module"] for item in binding.get("deferred_imports", [])]
    if deferred_modules:
        check = "import importlib, sys\nfor module in sys.argv[1:]:\n    importlib.import_module(module)"
        setup.append(shlex.join([python, "-B", "-c", check, *deferred_modules]))
    return "\n".join(setup)


def deferred_input_files(preflight):
    files = (preflight or {}).get("deferred_input_files", [])
    if not isinstance(files, list) or any(not isinstance(path, str) or not Path(path).is_absolute() for path in files):
        raise ValueError("deferred input checks require exact absolute file paths")
    return list(dict.fromkeys(files))


def render_startup_guard(python, modules, files, accelerator=None, devices=0, *, verify_python=False):
    if any(not isinstance(module, str) or not re.fullmatch(r"\w+(?:\.\w+)*", module) for module in modules):
        raise ValueError("deferred imports require Python module names")
    if not modules and not files and not accelerator:
        return ""
    code = """import importlib, json, os, sys
checks = json.loads(sys.argv[1])
if checks["python"] and os.path.abspath(sys.executable) != checks["python"]:
    raise RuntimeError(f"Expected Overlay interpreter {checks['python']}, got {sys.executable}")
for module in checks["modules"]:
    importlib.import_module(module)
for path in checks["files"]:
    if not os.path.isfile(path):
        raise FileNotFoundError(path)
    with open(path, "rb") as resource:
        resource.read(1)
if checks["accelerator"]:
    import torch
    torch.cuda.init()
    backend = "dcu" if torch.version.hip else "gpu"
    count = torch.cuda.device_count()
    if backend != checks["accelerator"] or count < checks["devices"]:
        raise RuntimeError(f"Expected {checks['devices']} {checks['accelerator']} devices, found {count} {backend}")
    print(f"{backend} visible devices: {count}", flush=True)
print("Compute-node startup checks passed", flush=True)
"""
    checks = {"python": python if verify_python else None,
              "modules": list(dict.fromkeys(modules)), "files": files,
              "accelerator": accelerator, "devices": devices}
    return shlex.join(["python" if verify_python else python, "-B", "-c", code, json.dumps(checks)]) + " || exit $?"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", type=Path, required=True)
    args = parser.parse_args()
    try:
        setup = overlay_setup(args.task_dir.resolve(strict=True))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        parser.exit(1, f"{exc}\n")
    print(setup)


if __name__ == "__main__":
    main()

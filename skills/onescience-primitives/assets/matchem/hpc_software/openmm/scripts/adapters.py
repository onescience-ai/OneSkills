"""Load the local application adapter and stage its inputs."""

import importlib.util
import pathlib
import re
import shutil
from typing import NamedTuple


class CaseConfig(NamedTuple):
    case: pathlib.Path
    executable: str
    input_file: pathlib.Path | None = None


REQUIRED = ("add_arguments", "configure", "environment_lines", "runtime_lines",
            "launch", "is_result", "DEFAULT_SCRIPT_NAME", "PACKAGE_ENV_VAR")


def stage_files(root, sources):
    """Stage bundled input files without changing or overwriting an existing case."""
    for relative, source in sources.items():
        if not source.is_file():
            raise ValueError(f"missing bundled input: {source}")
        destination = root / relative
        if destination.exists() and (not destination.is_file() or
                                     destination.read_bytes() != source.read_bytes()):
            raise ValueError(f"refusing to overwrite case input: {destination}")
    for relative, source in sources.items():
        destination = root / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copy2(source, destination)


def load_adapter(name):
    if not re.fullmatch(r"[a-z][a-z0-9-]*", name):
        raise ValueError("application name must contain only lowercase letters, digits and hyphens")
    path = pathlib.Path(__file__).resolve().with_name("adapter.py")
    if not path.is_file():
        raise ValueError(f"application adapter not installed: {path}")
    spec = importlib.util.spec_from_file_location(f"onescience_adapter_{name.replace('-', '_')}", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    if getattr(module, "APP_NAME", None) != name or any(not hasattr(module, key) for key in REQUIRED):
        raise ValueError(f"incomplete application adapter: {path}")
    return module

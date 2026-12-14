"""Resolve per-task metadata while retaining existing project bindings."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def component(value):
    if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}", value):
        return value
    return "id-" + hashlib.sha256(value.encode()).hexdigest()


def scoped(root, path):
    candidate = (root / path).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("path escapes the workspace")
    return candidate


def bound_path(root, value):
    """Explicit absolute paths are independent of the project metadata root."""
    path = Path(value).expanduser()
    return path.resolve() if path.is_absolute() else scoped(root, path)


def path_reference(root, path):
    return str(path.relative_to(root) if path.is_relative_to(root) else path)


def task_state_path(workspace, task_id=None, *, initialize=False):
    root = workspace.resolve()
    directory = root / ".onescience"
    legacy = directory / "task_state.json"
    if task_id is None:
        if initialize or (directory / "tasks").is_dir():
            raise ValueError("task_id is required in a shared workspace")
        path = legacy
    else:
        if not isinstance(task_id, str) or not task_id.strip():
            raise ValueError("a nonempty task_id is required")
        path = directory / "tasks" / component(task_id) / "task_state.json"
        if not path.parent.exists():
            if legacy.is_file() and legacy.resolve() == legacy:
                if json.loads(legacy.read_bytes()).get("task_id") == task_id:
                    return legacy
            elif not initialize and not (directory / "tasks").exists():
                path = legacy
    if path.resolve() != path:
        raise ValueError("task state must use its own workspace metadata path")
    if initialize:
        path.parent.mkdir(parents=True, exist_ok=True)
    return path


def read_task_state(path, task_id=None):
    state = json.loads(path.read_bytes())
    if task_id is not None and state.get("task_id") != task_id:
        raise ValueError("task state belongs to a different task")
    return state


def site_workspace(workspace, state_path):
    # Runsite and Installer both accept a task directory and own its .onescience/.
    return workspace if state_path.parent == workspace / ".onescience" else state_path.parent


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--task-id", required=True)
    args = parser.parse_args()
    workspace = args.workspace.resolve(strict=True)
    state = task_state_path(workspace, args.task_id, initialize=True)
    if state.is_file():
        read_task_state(state, args.task_id)
    print(json.dumps({"task_state_path": str(state), "task_dir": str(site_workspace(workspace, state))}))

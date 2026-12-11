"""Task-local layout, shared probing and registry helpers for provisioning."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import tempfile
import time
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

ENV_CACHE_ROOT = "ONESCIENCE_RESOURCE_HOME"
# Extra read-only shared roots the site pre-seeds data into, searched by name
# when the caller enables a shared ``find`` (nearest-first, offline-friendly).
# Path-separator separated, like the other roots.
ENV_SHARED_ROOTS = "ONESCIENCE_SHARED_ROOTS"

# A shared ``find`` is bounded so a mistyped root can never walk the whole
# filesystem: only the resolved roots are searched, only down to this many
# path segments below each root, and matched directories are not descended.
SHARED_FIND_MAX_DEPTH = 4
SHARED_FIND_MAX_SCAN = 20000


REGISTRY_VERSION = 1

KIND_DATASET = "dataset"
KIND_MODEL = "model"
VALID_KINDS = (KIND_DATASET, KIND_MODEL)
SHARED_ROOTS = {
    KIND_DATASET: Path("/public/share/sugonhpcapp01/onestore/onedatasets"),
    KIND_MODEL: Path("/public/share/sugonhpcapp01/onestore/onemodels"),
}

# Refuse to even start a download when the target volume has less than this
# much free space; a half-written cache is worse than a clean BLOCKED.
MIN_FREE_BYTES = 2 * 1024 ** 3


# ----------------------------------------------------------------------
# Paths
# ----------------------------------------------------------------------

RESOURCE_DIRECTORIES = {
    "raw_data": "data/raw", "pretrained_weights": "weights/pretrained", "models": "models",
}


class TaskPaths:
    def __init__(self, task_dir):
        if not task_dir:
            raise ValueError("resource preparation requires --task-run-dir")
        root = Path(task_dir).expanduser()
        if root.is_symlink():
            raise ValueError(f"task root must be a directory, without a final symlink: {root}")
        self.root = root.resolve()
        home = Path.home().resolve()
        if self.root == home or self.root in home.parents or (self.root.exists() and not self.root.is_dir()):
            raise ValueError(f"invalid task directory: {self.root}")
        self.cache = self.writable(os.environ.get(ENV_CACHE_ROOT) or ".onescience/resources")

    def writable(self, value):
        path = self.root / Path(value).expanduser()
        resolved = path.resolve()
        if not resolved.is_relative_to(self.root):
            raise ValueError(f"resource write path escapes the task directory: {path}")
        return resolved

    def destination(self, name, kind, role=None, directory=None):
        allowed = {"raw_data"} if kind == KIND_DATASET else {"pretrained_weights", "models"}
        if role is not None and role not in allowed:
            raise ValueError(f"resource role {role!r} is incompatible with {kind}")
        role = role or ("raw_data" if kind == KIND_DATASET else "pretrained_weights")
        return self.writable(Path(directory or RESOURCE_DIRECTORIES[role]) / name)

    def staging(self, destination):
        key = hashlib.sha256(os.fsencode(destination.relative_to(self.root))).hexdigest()
        return self.writable(self.cache / "staging" / key)

    @property
    def registry(self):
        return self.writable(self.cache / "resource_registry.json")


# ----------------------------------------------------------------------
# Visible-file statistics
# ----------------------------------------------------------------------

def is_visible_file(path: Path, root: Path) -> bool:
    try:
        parts = path.relative_to(root).parts
    except ValueError:
        return False
    return not any(part.startswith(".") for part in parts)


def visible_files(root: Path) -> Iterable[Path]:
    if not root.is_dir():
        return []
    return (p for p in root.rglob("*") if p.is_file() and is_visible_file(p, root))


def dir_stats(root: Path) -> Dict[str, int]:
    total_bytes = 0
    files = 0
    for p in visible_files(root):
        files += 1
        try:
            total_bytes += p.stat().st_size
        except OSError:
            continue
    return {"files": files, "bytes": total_bytes}


def is_populated(root: Path) -> bool:
    return root.is_dir() and any(True for _ in visible_files(root))


def content_digest(root: Path) -> str:
    """Stable fingerprint of a materialized resource (relative path + size).

    Not a substitute for provider-side checksums; it lets callers detect that
    a cache directory changed between two runs without re-hashing gigabytes.
    """
    if root.is_file():
        return hashlib.sha256(f"{root.name}:{root.stat().st_size}".encode("utf-8")).hexdigest()
    lines = []
    for p in sorted(visible_files(root), key=lambda x: str(x.relative_to(root))):
        try:
            size = p.stat().st_size
        except OSError:
            size = -1
        lines.append(f"{p.relative_to(root).as_posix()}:{size}")
    payload = "\n".join(lines).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


# ----------------------------------------------------------------------
# Probing
# ----------------------------------------------------------------------

def shared_roots(extra: Optional[List[str]] = None) -> List[Path]:
    """Existing shared roots to search, in caller-then-env order.

    Read-only: only directories that actually exist are returned, so a site
    without a shared store simply yields no roots and the ``find`` is a no-op.
    """
    raws: List[str] = list(extra or [])
    env = os.environ.get(ENV_SHARED_ROOTS) or ""
    raws.extend(part for part in env.split(os.pathsep) if part.strip())
    seen: set = set()
    out: List[Path] = []
    for raw in raws:
        raw = (raw or "").strip()
        if not raw:
            continue
        cand = Path(raw).expanduser()
        try:
            key = str(cand.resolve())
        except OSError:
            key = str(cand)
        if key in seen or not cand.is_dir():
            continue
        seen.add(key)
        out.append(cand)
    return out


def _name_key(text: str) -> str:
    return (text or "").lower().replace("-", "_")


def task_shared_matches(root: Path, names, max_depth=SHARED_FIND_MAX_DEPTH, min_depth=1, *,
                        on_error=None, on_limit=None):
    """Find named directories or files, with one bounded walk per root."""
    exact = {root / name: name for name in names}
    keys = {}
    for name in names:
        keys.setdefault(_name_key(Path(name).name), []).append(name)
    scanned = 0
    for directory, children, files in os.walk(root, onerror=on_error):
        directory = Path(directory)
        depth = len(directory.relative_to(root).parts) + 1
        if depth > max_depth:
            children.clear()
            continue
        children[:] = sorted(name for name in children if not name.startswith("."))
        files = sorted(name for name in files if not name.startswith("."))
        for entry in (*children, *files):
            scanned += 1
            if scanned > SHARED_FIND_MAX_SCAN:
                if on_limit is not None:
                    on_limit()
                return
            path = directory / entry
            aliases = keys.get(_name_key(entry), [])
            relative_parts = path.relative_to(root).parts
            alias = next((name for name in aliases if
                          tuple(map(_name_key, relative_parts[-len(Path(name).parts):]))
                          == tuple(map(_name_key, Path(name).parts))), None)
            if depth >= min_depth and path not in exact and alias is not None:
                yield path, alias
                if entry in children:
                    children.remove(entry)


def find_shared(name: str,
                extra_roots: Optional[List[str]] = None,
                max_depth: int = SHARED_FIND_MAX_DEPTH,
                max_scan: int = SHARED_FIND_MAX_SCAN
                ) -> List[Dict[str, Any]]:
    """Bounded name search across shared roots; returns populated hits.

    A directory matches when its basename equals ``name`` ignoring case and
    treating ``-``/``_`` as interchangeable. Only directories holding at least
    one visible file are returned (an empty skeleton is not a hit). The walk is
    depth-limited, matched directories are pruned from further descent, and a
    scan budget caps the total directories visited -- together these make a
    ``find`` over a large shared store cheap and, crucially, terminating.
    """
    needle = _name_key(name)
    hits: List[Dict[str, Any]] = []
    seen: set = set()
    scanned = 0
    for root in shared_roots(extra_roots):
        base_depth = len(root.parts)
        for dirpath, dirnames, _ in os.walk(root):
            d = Path(dirpath)
            if len(d.parts) - base_depth >= max_depth:
                dirnames[:] = []
            for sub in list(dirnames):
                scanned += 1
                if scanned > max_scan:
                    return hits
                sd = d / sub
                if _name_key(sub) != needle and sub.lower() != (name or "").lower():
                    continue
                dirnames.remove(sub)
                try:
                    key = str(sd.resolve())
                except OSError:
                    key = str(sd)
                if key in seen:
                    continue
                seen.add(key)
                stats = dir_stats(sd)
                if stats["files"] > 0:
                    hits.append({"path": key, "root": str(root),
                                 "files": stats["files"], "bytes": stats["bytes"]})
    return hits


def free_bytes(path: Path) -> Optional[int]:
    """Free space on the volume that ``path`` lives on (or will live on)."""
    target = path
    while not target.exists() and target.parent != target:
        target = target.parent
    try:
        usage = shutil.disk_usage(str(target))
    except OSError:
        return None
    return int(usage.free)


# ----------------------------------------------------------------------
# Registry
# ----------------------------------------------------------------------

def registry_load(path: Path) -> Dict[str, Any]:
    """Read the registry, silently rebuilding it when the file is unusable.

    A broken registry must not stop provisioning, but the caller is told about
    it through :func:`registry_status` so the repair is reported instead of
    happening invisibly.
    """
    data, _ = _registry_load_with_flag(path)
    return data


def registry_status(path: Path) -> Tuple[Dict[str, Any], Optional[str]]:
    """Return (registry, warning_or_None) for callers that must report repair."""
    return _registry_load_with_flag(path)


def _registry_load_with_flag(path: Path) -> Tuple[Dict[str, Any], Optional[str]]:
    if not path.is_file():
        return {"version": REGISTRY_VERSION, "resources": {}}, None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return ({"version": REGISTRY_VERSION, "resources": {}},
                f"resource_registry.json was unreadable ({exc.__class__.__name__}) "
                f"and will be treated as empty: {path}")
    if not isinstance(data, dict) or not isinstance(data.get("resources"), dict):
        return ({"version": REGISTRY_VERSION, "resources": {}},
                f"resource_registry.json had an unexpected shape and will be "
                f"treated as empty: {path}")
    return data, None


def registry_upsert(path: Path, name: str, kind: str, entry: Dict[str, Any]) -> Tuple[str, bool]:
    """Insert or refresh one entry; returns (registry_key, created)."""
    data = registry_load(path)
    key = f"{kind}:{name}"
    created = key not in data["resources"]
    merged = dict(data["resources"].get(key, {}))
    merged.update(entry)
    merged["name"] = name
    merged["kind"] = kind
    merged["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    data["resources"][key] = merged
    atomic_write_json(path, data)
    return key, created


def atomic_write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False,
                                     mode="w", encoding="utf-8") as stream:
        temporary = Path(stream.name)
        try:
            json.dump(payload, stream, indent=2, ensure_ascii=False)
            stream.close()
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

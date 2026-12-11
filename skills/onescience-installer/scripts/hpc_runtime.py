"""Stage a build's declared isolation dependencies from explicitly selected site roots."""
import argparse
import hashlib
import json
from pathlib import Path
import os
import shutil
import tempfile


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def digest(path):
    with path.open("rb") as stream:
        checksum = hashlib.sha256()
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            checksum.update(block)
        return checksum.hexdigest()


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, allow_nan=False).encode()).hexdigest()


def contains(root, path):
    return path == root or root in path.parents


def scoped(root, name):
    relative = Path(name)
    if relative.is_absolute() or not relative.parts or ".." in relative.parts:
        raise ValueError(f"expected a relative path: {name}")
    path = root / relative
    if not contains(root, path.resolve()):
        raise ValueError(f"path escapes {root}: {name}")
    return path


def files_for(recipe, sources):
    """Resolve source names and aliases without reading outside the selected roots."""
    result = {}
    for group, rules in recipe["sources"].items():
        if group not in sources:
            raise ValueError(f"missing authorized HPC runtime source: {group}")
        root = Path(sources[group]).resolve(strict=True)
        for pattern, destination in rules:
            scoped(root, pattern)
            matches = sorted(root.glob(pattern))
            if not matches:
                raise ValueError(f"HPC runtime source {group} is missing {pattern}")
            for match in matches:
                target = scoped(root, str(match.relative_to(root))).resolve(strict=True)
                if not target.is_file():
                    raise ValueError(f"expected an HPC runtime file: {match}")
                relative = Path(destination) / match.name if destination.endswith("/") else Path(destination)
                if relative in result and result[relative] != target:
                    raise ValueError(f"conflicting HPC runtime destination: {relative}")
                result[relative] = target
    return result


def verify(workspace, receipt):
    root = scoped(workspace, receipt["runtime_dir"]).resolve(strict=True)
    contents = read(root / "inventory.json")
    if fingerprint(contents) != receipt["inventory_sha256"]:
        raise ValueError("HPC runtime inventory fingerprint changed")
    executable = scoped(workspace, receipt["executable"])
    if digest(executable) != receipt["executable_sha256"]:
        raise ValueError("HPC executable fingerprint changed")
    for name, checksum in contents.items():
        path = scoped(root, name)
        if not path.is_file() or digest(path) != checksum:
            raise ValueError(f"HPC runtime file missing or changed: {name}")
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*") if not path.is_dir()}
    if actual != {*contents, "inventory.json"}:
        raise ValueError("unexpected files in the HPC runtime")
    return root


def stage(workspace, package, install_dir, executable, sources):
    workspace = workspace.resolve(strict=True)
    package_dir = scoped(workspace, install_dir)
    entry = scoped(package_dir.resolve(strict=True), executable)
    if not entry.is_file():
        raise ValueError(f"HPC executable missing: {entry}")
    recipe = package.get("isolated_runtime")
    if not recipe:
        raise ValueError("the selected HPC build has no isolated runtime declaration")
    files = files_for(recipe, sources)
    checksums = {}
    inventory = {}
    for name, source in files.items():
        if source not in checksums:
            checksums[source] = digest(source)
        inventory[str(name)] = checksums[source]
    inventory_sha256 = fingerprint(inventory)
    runtime_dir = package_dir / f"runtime-{inventory_sha256}"
    if runtime_dir.is_symlink():
        raise ValueError("HPC runtime installation cannot be a symbolic link")
    if not runtime_dir.exists():
        with tempfile.TemporaryDirectory(dir=package_dir, prefix=".runtime-") as temporary:
            staging = Path(temporary)
            copied = {}
            for name, source in files.items():
                path = scoped(staging, name)
                path.parent.mkdir(parents=True, exist_ok=True)
                if source in copied:
                    path.symlink_to(os.path.relpath(copied[source], path.parent))
                else:
                    shutil.copy2(source, path)
                    if digest(path) != checksums[source]:
                        raise ValueError(f"HPC runtime source changed during staging: {source}")
                    copied[source] = path
            (staging / "inventory.json").write_text(json.dumps(inventory, sort_keys=True) + "\n", encoding="utf-8")
            try:
                staging.rename(runtime_dir)
            except OSError:
                if runtime_dir.is_symlink() or not runtime_dir.is_dir():
                    raise
    receipt = {
        "software": package["software"],
        "build": package["build"],
        "recipe_sha256": fingerprint(recipe),
        "install_dir": str(package_dir.relative_to(workspace)),
        "executable": str(entry.relative_to(workspace)),
        "executable_sha256": digest(entry),
        "runtime_dir": str(runtime_dir.relative_to(workspace)),
        "inventory_sha256": inventory_sha256,
        "environment": recipe["environment"],
        "probe": recipe["probe"],
        "sources": {name: str(Path(sources[name]).resolve()) for name in recipe["sources"]},
    }
    verify(workspace, receipt)
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--package", type=Path, required=True, help="output from hpc_package.py")
    parser.add_argument("--install-dir", required=True, help="path relative to the workspace")
    parser.add_argument("--executable", required=True, help="path relative to the installation")
    parser.add_argument("--sources", type=Path, required=True, help="site-selected source roots by component")
    args = parser.parse_args()
    try:
        receipt = stage(args.workspace, read(args.package), args.install_dir, args.executable, read(args.sources))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"HPC runtime preparation failed: {error}\n")
    print(json.dumps({"hpc_runtime": receipt}, indent=2))


if __name__ == "__main__":
    main()

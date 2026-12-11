"""Optional delivery index; execution state belongs to the formal receipt."""

import hashlib
import json
from pathlib import Path


def file_record(path):
    path = Path(path)
    content = path.read_bytes()
    return {"path": str(path), "sha256": hashlib.sha256(content).hexdigest()}


def write_manifest(path, *, files, sources=()):
    manifest = {"schema_version": 2, "files": [file_record(item) for item in files]}
    if sources:
        manifest["sources"] = list(sources)
    with Path(path).open("x", encoding="utf-8") as stream:
        json.dump(manifest, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")
    return file_record(path)

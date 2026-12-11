"""Keep model source evidence and applicability outside knowledge Markdown."""

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path


FILENAME = "training.provenance.json"
SOURCE_HEADINGS = ("参考来源", "证据来源")


def fingerprint(content):
    return sha256(content.encode("utf-8")).hexdigest()


def load_provenance(content):
    if content is None:
        return {"schema_version": 1, "documents": {}}
    data = json.loads(content)
    if not isinstance(data, dict) or data.get("schema_version") != 1 or not isinstance(data.get("documents"), dict):
        raise ValueError("invalid model training provenance")
    for name, entry in data["documents"].items():
        if name not in {"training.md", "optimization.md"} and not (
            name.startswith("references/") and Path(name).suffix == ".md" and len(Path(name).parts) == 2
        ):
            raise ValueError("invalid provenance document path")
        if (not isinstance(entry, dict) or not isinstance(entry.get("versions"), list)
                or not all(isinstance(value, str) and value for value in entry["versions"])
                or not isinstance(entry.get("content_sha256"), str)):
            raise ValueError("invalid model document provenance")
    return data


def serialize(data):
    return json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def legacy_entry(content, covered_versions, version_pattern, version_key):
    from knowledge_merge import bounds, links

    versions = covered_versions(content)
    exact = {version_key(match.group()): match.group() for match in version_pattern.finditer(content)
             if version_key(match.group()) in versions}
    result = {"versions": sorted(exact.values()), "sources": [], "content_sha256": fingerprint(content)}
    for heading in SOURCE_HEADINGS:
        section = bounds(content, (heading,), required=False)
        if section:
            block = content[section[1]:section[2]]
            result["sources"].extend({"name": name, "url": url} for name, url in links(block, content))
            # Preserve applicability/availability qualifications as audit data, not knowledge sections.
            result.setdefault("legacy_source_notes", []).append(block.strip())
    return result


def checked_entry(data, name, content):
    entry = data["documents"].get(name)
    if entry is not None and entry["content_sha256"] != fingerprint(content):
        raise ValueError("model provenance does not match document content")
    return deepcopy(entry)


def document_versions(root, relative, content, checked_path, covered_versions, version_pattern, version_key):
    parts = Path(relative).parts
    folder = Path(*parts[:3])
    name = Path(*parts[3:]).as_posix()
    path = checked_path(root, str(folder / FILENAME))
    data = load_provenance(path.read_text(encoding="utf-8") if path.exists() else None)
    entry = checked_entry(data, name, content)
    if entry is None:
        return covered_versions(content)
    if not all(version_pattern.fullmatch(value) for value in entry["versions"]):
        raise ValueError("invalid provenance version")
    return {version_key(value) for value in entry["versions"]}


def strip_source_sections(content):
    from knowledge_merge import headings

    entries = list(headings(content))
    spans = []
    for index, (level, section, start, _) in enumerate(entries):
        if level == 2 and section[0] in SOURCE_HEADINGS:
            end = next((item[2] for item in entries[index + 1:] if item[0] <= level), len(content))
            spans.append((start, end))
    for start, end in reversed(spans):
        content = content[:start] + content[end:]
    return content.rstrip() + "\n" if spans else content


def remove_model_sources(args, checked_path, covered_versions, version_pattern, version_key):
    """Preview/apply a formatting migration, following only model training links."""
    from difflib import unified_diff
    from fcntl import LOCK_EX, LOCK_NB, flock
    import os
    import re
    from knowledge_merge import FENCE, REFERENCE_PATH, bounds, links, read_current, require, write_changes

    def prepare():
        root = args.assets.expanduser().resolve(strict=True)
        require(root.is_dir(), "assets must be a directory")
        edits, migrated, snapshot = {}, [], {}
        mains = sorted({*root.glob("*/models/*/training.md"), *root.glob("*/models/*/optimization.md")})
        folders = sorted({main.parent for main in mains})
        for folder in folders:
            folder_relative = folder.relative_to(root).as_posix()
            provenance_relative = folder_relative + "/" + FILENAME
            before_provenance = read_current(checked_path(root, provenance_relative))
            data = load_provenance(before_provenance)
            snapshot[provenance_relative] = before_provenance
            pending = [main for main in mains if main.parent == folder]
            seen = set()
            changed = False
            while pending:
                path = pending.pop()
                name = path.relative_to(folder).as_posix()
                if name in seen:
                    continue
                seen.add(name)
                relative = folder_relative + "/" + name
                before = read_current(checked_path(root, relative))
                require(before is not None, f"missing linked training document: {relative}")
                snapshot[relative] = before
                for _, url in links(before):
                    target = url.split("#")[0]
                    # References link relative to their own directory; follow model-local Markdown only.
                    candidate = path.parent / target
                    try:
                        ref = candidate.relative_to(folder).as_posix()
                    except ValueError:
                        continue
                    if REFERENCE_PATH.fullmatch(ref):
                        pending.append(checked_path(root, folder_relative + "/" + ref))
                entry = checked_entry(data, name, before)
                removed = [bounds(before, (heading,), required=False) for heading in SOURCE_HEADINGS]
                blocks = [before[item[1]:item[2]] for item in removed if item]
                if not blocks:
                    continue
                if entry is None:
                    entry = legacy_entry(before, covered_versions, version_pattern, version_key)
                after = strip_source_sections(before)
                # Remove dangling numeric citations only when defined by the removed source list.
                numbers = set(re.findall(r"(?m)^\s*(?:[-*]\s*)?\[(\d+)\]", "\n".join(blocks)))
                fence = None
                lines = []
                for line in after.splitlines(keepends=True):
                    marker = FENCE.fullmatch(line.rstrip("\r\n"))
                    if fence:
                        if marker and marker[1].startswith(fence) and not marker[2].strip():
                            fence = None
                    elif marker:
                        fence = marker[1]
                    else:
                        line = re.sub(r"\[(\d+)\]", lambda match: "" if match[1] in numbers else match[0], line)
                    lines.append(line)
                after = "".join(lines)
                entry["content_sha256"] = fingerprint(after)
                data["documents"][name] = entry
                edits[relative] = before, after
                migrated.append(relative)
                changed = True
            if changed:
                edits[provenance_relative] = before_provenance, serialize(data)
        if not edits:
            return {"status": "no_changes", "written": [], "documents": []}
        token = fingerprint(serialize({"assets": str(root), "snapshot": snapshot, "edits": edits}))
        if args.apply is not None:
            require(args.apply == token, "preview token does not match; review the new preview")
            return {**write_changes(root, edits, checked_path), "documents": migrated}
        diffs = {path: "".join(unified_diff((before or "").splitlines(keepends=True), after.splitlines(keepends=True),
                                           fromfile=path if before is not None else "/dev/null", tofile=path))
                 for path, (before, after) in edits.items()}
        return {"status": "preview", "preview_token": token, "diffs": diffs, "documents": migrated, "written": []}

    try:
        if args.apply is None:
            return prepare()
        descriptor = os.open(args.assets.expanduser().resolve(strict=True), os.O_RDONLY | os.O_DIRECTORY)
        try:
            flock(descriptor, LOCK_EX | LOCK_NB)
            return prepare()
        finally:
            os.close(descriptor)
    except (OSError, ValueError, RuntimeError) as error:
        return {"status": "rejected", "reason": str(error), "written": []}

from argparse import Namespace
from collections import Counter
from datetime import date
from difflib import unified_diff
from fcntl import LOCK_EX, LOCK_NB, flock
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import shutil
from stat import S_IMODE
from tempfile import NamedTemporaryFile
from urllib.parse import unquote, urlsplit


METADATA_KEYS = set("name type domain version visibility created_at updated_at description tags".split())
SECTION = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)\s*$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
CITATION = re.compile(r"\[([^\[\]\n]+)\]\(([^\s()]+)\)")
REFERENCE_PATH = re.compile(r"references/[a-z0-9]+(?:-[a-z0-9]+)*\.md")
PAPER_SECTION = re.compile(r"§\s*\d|附录\s*[A-Za-z0-9]")
NUMBERED_CITATION = re.compile(r"\[\s*\d+(?:\s*[,，;–-]\s*\d+)*\s*\]")
LINK_DEFINITION = re.compile(r"(?m)^\[([^\]\n]+)\]:\s*(https://\S+|[^\s]+)\s*$")
NAMED_REFERENCE = re.compile(r"\[([^\[\]\n]+)\]\[([^\[\]\n]+)\]")
MODEL_HEADER_METADATA = re.compile(
    r"(?m)^\s*(?:[-*+]\s+)?(?:适用版本|训练模式|官方仓库快照|证据类型|适用范围|证据边界)[：:]"
)


def source_heading(scope, markdown=""):
    if scope == "model" and re.search(r"(?m)^## 证据来源\s*$", markdown):
        return "证据来源"
    return "参考来源"


def links(markdown, context=None):
    definitions = {key.casefold(): url for key, url in LINK_DEFINITION.findall(context or markdown)}
    result = CITATION.findall(markdown)
    for label, key in NAMED_REFERENCE.findall(markdown):
        if label.isdecimal() and key.isdecimal() and key.casefold() not in definitions:
            # Adjacent legacy citations such as [1][2] are not named Markdown links.
            continue
        require(key.casefold() in definitions, f"undefined named reference: {key}")
        result.append((label, definitions[key.casefold()]))
    return result


def allowed_source(url, policy):
    if policy is None:
        return
    object_fields(policy, ("allowed_urls",))
    allowed = policy["allowed_urls"]
    require(isinstance(allowed, list) and allowed, "source policy needs explicit official URLs")
    parsed = urlsplit(url)
    for value in allowed:
        origin = urlsplit(text(value))
        require(origin.scheme == "https" and origin.hostname and not origin.username and not origin.password,
                "invalid official source URL")
        path = unquote(parsed.path)
        if (parsed.scheme == "https" and parsed.netloc == origin.netloc and ".." not in Path(path).parts
                and (path == origin.path.rstrip("/") or path.startswith(origin.path.rstrip("/") + "/"))):
            return
    raise ValueError(f"evidence outside the requested official sources: {url}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def object_fields(value, required, optional=()):
    require(isinstance(value, dict), "expected an object")
    fields = set(value)
    require(set(required) <= fields <= set(required) | set(optional), f"invalid fields: {sorted(fields)}")
    return value


def text(value):
    require(isinstance(value, str) and value.strip(), "expected nonempty text")
    return value.strip()


def normalized(value):
    return " ".join(value.split())


def headings(markdown):
    stack = []
    offset = 0
    fence = None
    for line in markdown.splitlines(keepends=True):
        stripped = line.rstrip("\r\n")
        marker = FENCE.fullmatch(stripped)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        elif match := SECTION.fullmatch(stripped):
            level = len(match[1])
            while stack and stack[-1][0] >= level:
                stack.pop()
            title = match[2].strip()
            stack.append((level, title))
            yield level, tuple(item[1] for item in stack if item[0] > 1), offset, offset + len(line)
        offset += len(line)
    require(fence is None, "unclosed Markdown code fence")


def bounds(markdown, section, required=True):
    matches = []
    entries = list(headings(markdown))
    for index, (level, key, start, body_start) in enumerate(entries):
        if key == section:
            next_start = next((item[2] for item in entries[index + 1:] if item[0] <= level), len(markdown))
            matches.append((start, body_start, next_start))
    require(len(matches) <= 1 and (matches or not required), f"missing or ambiguous section: {section}")
    return matches[0] if matches else None


def approved_headings(template, target):
    scope = target["scope"]
    key = target.get("topic", target.get("document"))
    if scope in {"common", "model"}:
        require(re.search(r"(?m)^### 3\.5 ", template), "missing knowledge review template")
        # Common topic tables are extensible knowledge frameworks, not a heading whitelist.
        return []
    if scope == "domain":
        for block in re.split(r"(?m)^#### 3\.2\.\d+ ", template)[1:]:
            if block.splitlines()[0].startswith(f"`{key}/knowledge.md`"):
                body = re.split(r"(?m)^### ", block)[0]
                names = re.findall(r"(?m)^\| ([^|]+?) \|", body)[1:]
                if target["domain"] != "climate" and key == "model-design":
                    replacements = {"气象数据表示与编码": "数据表示与编码", "地理信息与位置编码": "位置与几何编码"}
                    names = [replacements.get(name, name) for name in names if name != "垂直气压层建模"]
                require(names, f"missing topic template: {key}")
                return [*names, "参考来源"]
    else:
        row_key = f"{key}.md" if scope == "model" else key
        block = re.search(r"(?ms)^#### 3\.5\.4 .*?\n(.*?)(?=^## |\Z)", template)
        if not block:
            block = re.search(r"(?ms)^### 3\.5 .*?\n(.*?)(?=^## |\Z)", template)
        match = re.search(rf"(?m)^\| `{re.escape(row_key)}` \| ([^|]+?) \|", block[1]) if block else None
        if match:
            return ["适用范围", *match[1].split("；"), "限制与缺口", "证据来源"]
    raise ValueError(f"missing template for {scope}/{key}")


def validate_markdown(markdown, approved, scope):
    entries = list(headings(markdown))
    require(entries and entries[0][0] == 1 and sum(entry[0] == 1 for entry in entries) == 1, "expected one H1")
    sections = [entry[1][0] for entry in entries if entry[0] == 2]
    require(len(sections) >= (1 if scope == "model" else 2) and len(sections) == len(set(sections)), "expected substantive, unique H2 sections")
    require(len({entry[1] for entry in entries}) == len(entries), "duplicate section heading")
    require(all(entry[0] == len(entry[1]) + 1 for entry in entries), "skipped Markdown heading level")
    sources = source_heading(scope, markdown)
    if scope != "model":
        require(sections[-1] == sources, f"last H2 must be {sources}")
    if scope == "model":
        require(not {"参考来源", "证据来源"}.intersection(sections), "model source sections belong in training.provenance.json")
        first_h2 = next(entry[2] for entry in entries if entry[0] == 2)
        require(not MODEL_HEADER_METADATA.search(markdown[:first_h2]),
                "model introduction must contain knowledge, not source metadata; use provenance or the maintenance report")
        knowledge = markdown
        require(not any(urlsplit(url).scheme or urlsplit(url).netloc for _, url in LINK_DEFINITION.findall(knowledge)),
                "model source citations belong in provenance")
        require(not NUMBERED_CITATION.search(knowledge), "model knowledge must not contain citation markers")
        require(not re.search(r"https?://", knowledge)
                and all(not urlsplit(url).scheme and not urlsplit(url).netloc for _, url in links(knowledge, markdown)),
                "model source citations belong in provenance; local knowledge links are allowed")
    if approved:
        require([name for name in approved if name in sections] == sections, "unknown or misordered H2")
        if scope != "domain":
            require(len(sections) >= 4 and sections[0] == "适用范围" and sections[-2] == "限制与缺口", "missing scope, technical knowledge or limitations")
    for _, section, start, end in entries:
        if section:
            _, _, section_end = bounds(markdown, section)
            require(markdown[end:section_end].strip(), f"empty section at offset {start}")
    structured_model = scope == "model" and not bounds(markdown, ("适用范围",), required=False)
    if scope == "common" or structured_model:
        require(not NUMBERED_CITATION.search(markdown), "knowledge reviews require named citations, not numeric markers")
        technical = [name for name in sections if name not in {sources, "适用范围", "限制与缺口"}]
        require(technical, "knowledge review needs technical knowledge points")
        for name in technical:
            strategies = [entry for entry in entries if entry[0] == 3 and entry[1][0] == name]
            require(strategies, f"knowledge point requires H3 strategies: {name}")
            for _, section, _, start in strategies:
                _, _, end = bounds(markdown, section)
                prose = NAMED_REFERENCE.sub("", CITATION.sub("", markdown[start:end]))
                prose = re.sub(r"(?m)^\s*(?:详细知识|参考来源|来源)[：:]?\s*[。.]?\s*$", "", prose)
                require(re.search(r"[\w\u4e00-\u9fff]", prose), f"strategy needs explanatory prose, not only links: {section}")


def insert_block(markdown, position, block):
    before = markdown[:position]
    newline = "\r\n" if "\r\n" in markdown else "\n"
    separator = "" if not before or before.endswith(newline * 2) else newline if before.endswith(newline) else newline * 2
    return before + separator + newline.join(block.strip().splitlines()) + newline * 2 + markdown[position:]


def patch_body(markdown, change, body, approved, scope):
    action = change["action"]
    if action == "review":
        if markdown == body:
            return markdown
        require(markdown == change["old"], "review requires the exact full previous document; preview again")
        return body
    section = tuple(text(part) for part in change["section"])
    require(len(section) in {1, 2} and all("\n" not in part and "\r" not in part for part in section), "invalid section selector")
    sources = source_heading(scope, markdown)
    require(section[0] not in {"参考来源", "证据来源"} if scope == "model" else section[0] != sources,
            "source section is maintained outside model knowledge")
    if approved:
        require(section[0] in approved, f"section outside template: {section[0]}")
    if action in {"new_strategy", "add_section"}:
        require((action == "new_strategy" and len(section) == 2 and scope in {"common", "domain", "model", "reference"}) or
                (action == "add_section" and len(section) == 1 and scope != "domain"), "new strategy requires a training H3; add_section requires a non-domain H2")
        existing = bounds(markdown, section, required=False)
        if existing:
            require(normalized(body) in normalized(markdown[existing[1]:existing[2]]), "section already exists: supplement it instead")
            return markdown
        require(normalized(change["new"]) not in normalized(markdown), "new text is already present under another heading")
        parent = bounds(markdown, section[:1], required=False)
        if not parent:
            later_headings = approved[approved.index(section[0]) + 1:] if approved else [sources]
            later = [bounds(markdown, (title,), required=False) for title in later_headings]
            position = min((item[0] for item in later if item), default=len(markdown))
            heading = f"## {section[0]}" + (f"\n\n### {section[1]}" if len(section) == 2 else "")
            return insert_block(markdown, position, f"{heading}\n\n{body}")
        comparison = bounds(markdown, (section[0], "策略比较与选择"), required=False)
        return insert_block(markdown, comparison[0] if comparison else parent[2], f"### {section[1]}\n\n{body}")

    _, start, end = bounds(markdown, section)
    next_heading = next((entry[2] for entry in headings(markdown) if start <= entry[2] < end), end)
    existing = markdown[start:next_heading]
    newline = "\r\n" if "\r\n" in markdown else "\n"
    old = newline.join(text(change["old"]).splitlines())
    if action == "supplement":
        anchor = re.compile(rf"(?m)^{re.escape(old)}(?=\r?$)")
        matches = list(anchor.finditer(existing))
        require(len(matches) == 1, "supplement requires one exact whole-line or paragraph anchor in the selected section")
        if normalized(change["new"]) in normalized(existing):
            return markdown
        position = start + matches[0].end()
        following = re.match(r"(?:\r?\n)+", markdown[position:next_heading])
        return insert_block(markdown, position + (len(following[0]) if following else 0), body)
    require(not any(char in old + body for char in "\n\r"), "correction must replace one sentence or line")
    count = existing.count(old)
    if body in existing and not count:
        return markdown
    require(count == 1 and old not in body, "correction requires one exact old statement and a distinct replacement")
    return markdown[:start] + existing.replace(old, body, 1) + markdown[next_heading:]


def valid_link(url, path, boundary):
    parsed = urlsplit(url)
    if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password:
        return
    require(not parsed.scheme and not parsed.netloc and not parsed.path.startswith("/"), f"invalid link: {url}")
    dest = (path.parent / unquote(parsed.path)).resolve() if parsed.path else path.resolve()
    require(any(dest.is_relative_to(root) for root in boundary) and dest.is_file(), f"broken or out-of-scope link: {url}")


def metadata_update(original, target, opts, actions):
    today = date.today().isoformat()
    if original is None:
        data = {"name": target["topic"], "type": "training", "domain": target["domain"], "version": "1.0.0",
                "visibility": "public", "created_at": today, "updated_at": today,
                "description": opts.get("description"), "tags": opts.get("tags")}
    else:
        require(not opts, "metadata overrides are only for a new topic card")
        data = object_fields(json.loads(original), METADATA_KEYS)
    require((data["name"], data["type"], data["domain"], data["visibility"]) ==
            (target["topic"], "training", target["domain"], "public"), "metadata identity does not match the selected topic")
    text(data["description"])
    tags = data["tags"]
    require(isinstance(tags, list) and all(isinstance(tag, str) and tag.strip() for tag in tags), "invalid metadata tags")
    require(len(set(tags)) == len(tags) and {"model-training", f"train:scope:{target['scope']}", f"train:topic:{target['topic']}"} <= set(tags)
            and [tag for tag in tags if tag.startswith("train:scope:")] == [f"train:scope:{target['scope']}"], "invalid training tags")
    for key in ("created_at", "updated_at"):
        require(date.fromisoformat(text(data[key])).isoformat() == data[key], "invalid metadata date")
    require(data["created_at"] <= data["updated_at"] <= today, "invalid metadata date order")
    version = re.fullmatch(r"(0|[1-9]\d*)\.(0|[1-9]\d*)\.(0|[1-9]\d*)", text(data["version"]))
    require(version, "metadata version is not SemVer")
    if original is not None:
        major, minor, patch = map(int, version.groups())
        data["version"] = f"{major}.{minor}.{patch + 1}" if actions == {"correct"} else f"{major}.{minor + 1}.0"
        data["updated_at"] = today
    return json.dumps(data, ensure_ascii=False, indent=2) + "\n"


def read_current(path):
    if not path.exists():
        return None
    require(path.is_file(), f"not a regular file: {path}")
    return path.read_bytes().decode("utf-8")


def staged_file(path, content):
    with NamedTemporaryFile(dir=path.parent, prefix=".knowledge-", delete=False) as staged:
        temporary = Path(staged.name)
        try:
            staged.write(content.encode("utf-8"))
            staged.flush()
            os.fchmod(staged.fileno(), S_IMODE(path.stat().st_mode) if path.exists() else 0o644)
            os.fsync(staged.fileno())
        except BaseException:
            temporary.unlink(missing_ok=True)
            raise
    return temporary


def write_changes(root, edits, checked_path):
    staged = {}
    applied = []
    dirs = []
    try:
        for relative, (before, after) in edits.items():
            path = checked_path(root, relative)
            require(read_current(path) == before, f"target changed: {relative}")
            for parent in reversed(list(path.parents)):
                if not parent.exists():
                    parent.mkdir()
                    dirs.append(parent)
            staged[relative] = staged_file(path, after)
        for relative, (before, _) in edits.items():
            path = checked_path(root, relative)
            require(read_current(path) == before, f"target changed: {relative}")
            os.replace(staged[relative], path)
            applied.append(relative)
    except (OSError, ValueError) as error:
        rollback_failed = []
        for relative in reversed(applied):
            before, after = edits[relative]
            try:
                path = checked_path(root, relative)
                require(read_current(path) == after, f"concurrent edit: {relative}")
                if before is None:
                    path.unlink()
                else:
                    rollback = staged_file(path, before)
                    try:
                        os.replace(rollback, path)
                    finally:
                        rollback.unlink(missing_ok=True)
            except (OSError, ValueError):
                rollback_failed.append(relative)
        return {"status": "write_failed", "reason": str(error), "rollback_failed": rollback_failed}
    finally:
        for temp in staged.values():
            temp.unlink(missing_ok=True)
        for parent in reversed(dirs):
            try:
                parent.rmdir()
            except OSError:
                pass
    return {"status": "applied", "written": list(edits)}


def run_merge(args, **helpers):
    try:
        if args.apply is None:
            return prepare_merge(args, **helpers)
        descriptors = os.open(args.assets.expanduser().resolve(strict=True), os.O_RDONLY | os.O_DIRECTORY)
        try:
            flock(descriptors, LOCK_EX | LOCK_NB)
            return prepare_merge(args, **helpers)
        finally:
            os.close(descriptors)
    except (OSError, ValueError, RuntimeError) as error:
        return {"status": "rejected", "reason": str(error), "written": []}


def prepare_merge(args, locate, checked_path, read_lines, covered_versions, version_pattern, version_key):
    plan_path = args.plan.resolve(strict=True)
    plan = object_fields(json.loads(plan_path.read_text(encoding="utf-8")), ("target", "changes"), ("create", "references", "source_policy"))
    target = plan["target"]
    require(isinstance(target, dict) and target.get("scope") in ("common", "domain", "model"), "invalid target scope")
    scope = target["scope"]
    keys = ("model", "document") if scope == "model" else ("topic",)
    object_fields(target, ("scope", "domain", *keys))
    for value in target.values():
        require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]+", value), "invalid target identifier")
    route = locate(Namespace(assets=args.assets, request="", scope=scope, domain=target["domain"], model=target.get("model"),
                             topic=[target["topic"]] if "topic" in target else None,
                             document=[target["document"]] if "document" in target else None))
    require(route["status"] == "ready", f"unresolved merge target: {route.get('reason')}")
    root = Path(route["assets"])
    selection = route["targets"][0]
    main = selection["relative_path"]
    folder = str(Path(main).parent)
    require(route["domain"] == target["domain"] and (scope != "model" or route["model"] == target["model"]), "use the exact asset identity, not a model alias")
    repository_template = Path(__file__).resolve().parents[3] / "docs/model-training-knowledge-plan.md"
    default_template = next((parent / "docs/model-training-knowledge-plan.md" for parent in root.parents if (parent / "docs/model-training-knowledge-plan.md").is_file()), repository_template)
    template_path = args.template or default_template
    require(template_path and template_path.is_file(), "pass --template for the target knowledge library")
    template = template_path.read_text(encoding="utf-8")
    approved = approved_headings(template, target)
    link_roots = (root, template_path.resolve().parent.parent)
    model_metadata = read_current(checked_path(root, f"{folder}/metadata.json")) if scope == "model" else None
    creates = plan.get("references", {})
    require(isinstance(creates, dict), "references must be a mapping")
    require(all(REFERENCE_PATH.fullmatch(path) for path in creates), "invalid new reference path")
    edits, outcomes, verified = {}, [], {}
    provenance_before = None
    provenance = None
    if scope == "model":
        from model_provenance import FILENAME, checked_entry, fingerprint as content_fingerprint, legacy_entry, load_provenance, serialize

        provenance_path = f"{folder}/{FILENAME}"
        provenance_before = read_current(checked_path(root, provenance_path))
        provenance = load_provenance(provenance_before)

    replay = []
    current = {}
    changes = plan["changes"]
    require(isinstance(changes, list) and changes, "changes must be a nonempty list")

    def load(relative, entry_scope, options):
        before = read_current(checked_path(root, relative))
        if before is None:
            fields = ("title", "intro")
            optional = ("description", "tags") if relative == main and scope != "model" else ("limitations", "versions") if entry_scope == "model" else ()
            object_fields(options, fields, optional)
            title, intro = text(options["title"]), text(options["intro"])
            require(len(title.splitlines()) == 1 and not list(headings(intro)) and not PAPER_SECTION.search(title + intro), "invalid initial title or introduction")
            if entry_scope == "model":
                versions = options.get("versions", [])
                require(isinstance(versions, list) and versions
                        and all(isinstance(value, str) and version_pattern.fullmatch(value) for value in versions),
                        "model create versions must be exact version identifiers")
                entry = {"versions": list(dict.fromkeys(versions)), "sources": []}
                if options.get("limitations"):
                    entry["limitations"] = text(options["limitations"])
                provenance["documents"][relative.removeprefix(folder + "/")] = entry
                after = f"# {title}\n\n{intro}\n\n"
            else:
                after = f"# {title}\n\n{intro}\n\n## 参考来源\n"
        else:
            after = before
            if entry_scope == "model":
                name = relative.removeprefix(folder + "/")
                entry = checked_entry(provenance, name, before)
                provenance["documents"][name] = entry if entry is not None else legacy_entry(
                    before, covered_versions, version_pattern, version_key)
        return before, after

    for operation in changes:
        change = object_fields(operation, ("action", "claim", "scope", "reason"), ("section", "old", "old_scope", "new", "evidence", "reference", "coverage", "versions"))
        action = change["action"]
        require(action in ("supplement", "new_strategy", "add_section", "correct", "preserve", "defer", "review"), "unknown merge action")
        claim_scope = change["scope"]
        require(isinstance(claim_scope, dict) and claim_scope and all(isinstance(item, str) and item.strip() for item in claim_scope.values()), "claim scope must be explicit")
        summary = {"action": action, "claim": text(change["claim"]), "reason": text(change["reason"]), "scope": claim_scope}
        if action in ("preserve", "defer"):
            outcomes.append({**summary, "status": "unchanged"})
            continue
        is_review = action == "review"
        require(not is_review or scope in {"common", "model"}, "review restructuring requires common or model knowledge")
        require(isinstance(change.get("section"), list), "section must be an array of headings")
        require(not is_review or change["section"] == [], "review uses the whole document and requires section=[]")
        require(("coverage" in change) == is_review, "review requires strategy evidence coverage")
        require("versions" not in change or (is_review and scope == "model"), "versions only updates model review applicability")
        require(all(not PAPER_SECTION.search(text(part)) for part in change["section"]), "section selector contains a numbered paper section")
        require(("old" in change) == (action in {"supplement", "correct", "review"}), "supplement, correct and review require exact old text")
        require(("old_scope" in change) == (action == "correct"), "correct requires an explicit old_scope")
        if action == "correct":
            require(change["old_scope"] == claim_scope, "correction changes the old scope; preserve separate conditions instead")
        body = text(change.get("new")) + ("\n" if is_review else "")
        require((is_review or not list(headings(body))) and not PAPER_SECTION.search(body), "new body contains a heading or numbered paper section")
        reference = change.get("reference")
        if reference is not None:
            require(REFERENCE_PATH.fullmatch(text(reference)), "reference outside selected training topic")
        relative = f"{folder}/{reference}" if reference else main
        entry_scope = ("model" if scope == "model" else "reference") if reference else scope
        relative_path = checked_path(root, relative)
        if relative not in current:
            current[relative] = load(relative, entry_scope, creates.get(reference) if reference else plan.get("create"))
        before, working = current[relative]
        require(not is_review or before is not None or reference in creates, "review requires an existing document or an explicitly created reference")
        if scope == "model":
            declared = claim_scope.get("version", "")
            mode = text(claim_scope.get("mode"))
            require(version_pattern.fullmatch(declared), "model claim scope requires one exact version and mode")
            version = version_key(declared)
            entry = provenance["documents"][relative.removeprefix(folder + "/")]
            if "versions" in change:
                values = change["versions"]
                require(isinstance(values, list) and values and all(isinstance(v, str) and version_pattern.fullmatch(v) for v in values),
                        "review versions must be exact version identifiers")
                entry["versions"] = list(dict.fromkeys(values))
            existing_versions = {version_key(value) for value in entry["versions"]}
            if action == "correct":
                require(version in existing_versions, "correction version not declared in the model document")
                if len(existing_versions) > 1:
                    old = text(change["old"])
                    require({version_key(match.group()) for match in version_pattern.finditer(old)} == {version} and mode in old,
                            "correction of a multi-version document requires version and mode in the exact old claim")
            require(version in existing_versions, "declare the model version in provenance before editing technical claims")
            if not is_review and change["section"] != ["适用范围"] and len(existing_versions) > 1:
                require(version in {version_key(match.group()) for match in version_pattern.finditer(body)} and mode in body,
                        "new claims in a multi-version model document must state their version and mode")

        evidence = change.get("evidence")
        require(isinstance(evidence, list) and evidence, "every edit requires local evidence")
        citations = {}
        for unit in evidence:
            item = object_fields(unit, ("source", "locator", "quote", "citation", "scope", "relation"))
            require(item["relation"] == ("contradicts" if action == "correct" else "supports"), "wrong evidence relation for action")
            require(item["scope"] == claim_scope, "evidence scope differs from the claim; preserve separate conditions instead")
            location = object_fields(item["locator"], ("line",), ("end_line",))
            first = location["line"]
            last = location.get("end_line", first)
            require(type(first) is int and type(last) is int and 1 <= first <= last, "invalid evidence line range")
            source = (plan_path.parent / text(item["source"])).resolve(strict=True)
            if source not in verified:
                require(source.is_file(), "evidence must be a local file")
                require(source.stat().st_size <= 16 * 1024 * 1024, "evidence file is too large")
                fingerprint = sha256(source.read_bytes()).hexdigest()
                extracted = read_lines(source, shutil.which("pdftotext"), Counter())
                require(extracted and fingerprint == sha256(source.read_bytes()).hexdigest(), f"unreadable or changed evidence: {source}")
                verified[source] = (extracted[0], fingerprint)
            lines = verified[source][0]
            require(last <= len(lines) and normalized(text(item["quote"])) in normalized(" ".join(lines[first - 1:last])),
                    f"evidence quote not found at lines {first}-{last}: {source}")
            citation = text(item["citation"])
            link = CITATION.fullmatch(citation)
            require(link, "citation must be one Markdown link")
            valid_link(link[2], relative_path, link_roots)
            allowed_source(link[2], plan.get("source_policy"))
            citations[link[2]] = citation
        if is_review:
            validate_markdown(body, [], "model" if scope == "model" else "common")
            coverage = change["coverage"]
            require(isinstance(coverage, list) and coverage, "review requires strategy evidence coverage")
            covered, used = set(), set()
            for unit in coverage:
                object_fields(unit, ("section", "evidence"))
                require(isinstance(unit["section"], list) and len(unit["section"]) == 2, "coverage selects one H3 strategy")
                section = tuple(text(part) for part in unit["section"])
                require(section not in covered, "duplicate strategy coverage")
                _, start, end = bounds(body, section)
                indexes = unit["evidence"]
                require(isinstance(indexes, list) and indexes and all(type(i) is int and 0 <= i < len(evidence) for i in indexes), "invalid coverage evidence indexes")
                if scope != "model":
                    cited_urls = {url for _, url in links(body[start:end], body)}
                    require(all(CITATION.fullmatch(evidence[i]["citation"])[2] in cited_urls for i in indexes),
                            "strategy must name its supporting evidence")
                covered.add(section)
                used.update(indexes)
            strategies = {section for level, section, _, _ in headings(body) if level == 3}
            require(covered == strategies and used == set(range(len(evidence))), "every strategy and evidence item must be covered")
        for citation in citations.values():
            if scope != "model" and not is_review and citation not in body:
                separator = "\n\n" if scope == "model" and change["section"] == ["适用范围"] and action == "supplement" else " "
                body += f"{separator}{citation}"
        updated = patch_body(working, change, body, None if reference else approved, entry_scope)
        replay.append((relative, change, body, None if reference else approved, entry_scope))
        if updated != working and scope != "model":
            sources = (source_heading(entry_scope, updated),)
            _, start, end = bounds(updated, sources)
            for url, citation in citations.items():
                if url not in {existing_url for _, existing_url in links(updated[start:end], updated)}:
                    updated = insert_block(updated, end, f"- {citation}")
                    end = len(updated)
        if updated != working:
            current[relative] = before, updated
            if scope == "model":
                entry = provenance["documents"][relative.removeprefix(folder + "/")]
                for url, citation in citations.items():
                    if not any(item["url"] == url for item in entry["sources"]):
                        entry["sources"].append({"name": CITATION.fullmatch(citation)[1], "url": url})
                for index, unit in enumerate(evidence):
                    source = (plan_path.parent / unit["source"]).resolve(strict=True)
                    record = {"section": change["section"], "scope": claim_scope, "relation": unit["relation"],
                              "url": CITATION.fullmatch(unit["citation"])[2], "locator": unit["locator"],
                              "source_sha256": verified[source][1], "quote_sha256": content_fingerprint(unit["quote"])}
                    if is_review:
                        record["covered_sections"] = [item["section"] for item in change["coverage"] if index in item["evidence"]]
                    if record not in entry.setdefault("evidence", []):
                        entry["evidence"].append(record)
        outcomes.append({**summary, "path": relative, "section": change["section"], "evidence": evidence,
                         **({"old": change["old"], "new": change["new"], "old_scope": change["old_scope"]} if action == "correct" else {}),
                         **({"coverage": change["coverage"]} if is_review else {}),
                         "status": "changed" if updated != working else "unchanged"})

    actions = {item["action"] for item in outcomes if item["status"] == "changed"}
    if not actions:
        return {"status": "no_changes", "outcomes": outcomes, "written": []}
    for relative, change, body, allowed, entry_scope in replay:
        final = current[relative][1]
        require(patch_body(final, change, body, allowed, entry_scope) == final, "merge actions overlap; combine them into one patch")
    main_before, main_after = current[main] if main in current else load(main, scope, plan.get("create"))
    require(main_before is not None or (main in current and main_before != main_after), "new topic must have a substantive main document")
    if scope == "model":
        require({version_key(item["scope"]["version"]) for item in outcomes if item["status"] == "changed"} <= {version_key(value) for value in provenance["documents"][Path(main).name]["versions"]},
                "every edited model version must remain declared in the final scope")
    for relative, (before, after) in current.items():
        if before == after:
            continue
        if relative != main:
            rel = relative.removeprefix(f"{folder}/")
            require(any(level == 3 and section[-1] != "策略比较与选择" and any(url.split("#")[0] == rel for _, url in links(main_after[start:bounds(main_after, section)[2]], main_after))
                        for level, section, _, start in headings(main_after)), "reference must be linked from a strategy in its main card")
        validate_markdown(after, approved if relative == main else None, scope if scope in {"common", "model"} else scope if relative == main else "reference")
        previous_links = {url for _, url in links(before or "")}
        for _, url in links(after):
            if url not in previous_links:
                linked = (Path(relative).parent / url.split("#")[0]).as_posix()
                if relative == main and (url.startswith("references/") or url.startswith("./references/")):
                    ref = url.split("#")[0]
                    require(REFERENCE_PATH.fullmatch(ref), "invalid topic reference link")
                    checked_path(root, linked)
                    if linked in current or checked_path(root, linked).is_file():
                        continue
                valid_link(url, checked_path(root, relative), link_roots)
        edits[relative] = before, after
        if scope == "model":
            provenance["documents"][relative.removeprefix(folder + "/")]["content_sha256"] = content_fingerprint(after)
    if scope == "model":
        # A reference-only edit can load its unchanged main card for applicability checks.
        main_entry = provenance["documents"][Path(main).name]
        main_entry["content_sha256"] = content_fingerprint(main_after)
        provenance_after = serialize(provenance)
        if provenance_before != provenance_after:
            edits[provenance_path] = provenance_before, provenance_after
    if scope != "model":
        meta_path = selection["metadata_path"]
        original = read_current(checked_path(root, meta_path))
        require((main_before is None) == (original is None), "incomplete card: main and metadata must both exist or both be new")
        options = {key: plan["create"][key] for key in ("description", "tags") if plan.get("create") and key in plan["create"]} if original is None else {}
        edits[meta_path] = original, metadata_update(original, target, options, actions)
    token = sha256(json.dumps([str(root), template, main_before, model_metadata, provenance_before, plan, edits, {str(path): data[1] for path, data in verified.items()}],
                              ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    if args.apply is not None:
        require(args.apply == token, "preview token does not match; review the new preview")
        return {**write_changes(root, edits, checked_path), "outcomes": outcomes}
    diffs = {rel: "".join(unified_diff((before or "").splitlines(keepends=True), after.splitlines(keepends=True),
                                       fromfile=rel if before is not None else "/dev/null", tofile=rel))
             for rel, (before, after) in edits.items()}
    return {"status": "preview", "preview_token": token, "diffs": diffs, "outcomes": outcomes, "written": []}

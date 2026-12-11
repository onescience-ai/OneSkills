#!/usr/bin/env python3

import argparse
from collections import Counter
from html.parser import HTMLParser
from importlib.util import find_spec
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


DOMAINS = {
    "bio": ("生信", "生物信息", "单细胞", "biology", "bioinformatics", "single cell"),
    "matchem": ("材料", "原子势", "material science", "materials", "materials science"),
    "cfd": ("流体", "计算流体力学", "fluid dynamics"),
    "climate": ("气象", "气候", "天气预报", "meteorology", "weather forecasting", "oceanography"),
}
ASSET_DOMAINS = ("general", *DOMAINS)
SCOPES = ("common", "domain", "model")
TOPICS = (
    "task-data", "model-design", "training-strategy", "training-experience",
    "experiment-design", "evaluation", "optimization",
)
DOCUMENTS = ("training", "optimization")
MODEL_ALIASES = {("climate", "pangu"): ("pangu-weather",)}
COMMON_CUE = re.compile(r"跨领域|跨学科|跨域|general/training|cross[- ]domain", re.I)
COMMON_HINT = re.compile(r"(?:机器学习|深度学习|通用)\s*(?:等|的)?\s*(?:模型)?\s*(?:训练|调优)|(?:general|common) training", re.I)
DOMAIN_CUE = re.compile(r"(?<!跨)领域(?:\s*(?:的|内|通用)*\s*(?:模型)?\s*(?:训练|调优|选型|知识|策略)|通用)|domain[- ](?:level|wide)", re.I)
MODEL_CUE = re.compile(r"单(?:个|一)?模型|指定模型|原生训练|官方(?:入口|配置)|model[- ]specific", re.I)
TUNING_CUE = re.compile(r"调优|超参(?:数)?搜索|(?<![\w-])(?:tuning|optimization)(?![\w-])", re.I)
TRAINING_CUE = re.compile(r"训练|training", re.I)
COMPLETE_MODEL_CUE = re.compile(r"完整(?:的)?训练知识|complete training knowledge", re.I)
EXAMPLE_CUE = re.compile(r"(?:例如|比如|以|如|e\.g\.|such as|for example)\s*[`\"“]?$", re.I)
VERSION_NUMBER = r"\d+(?:\.\d+){1,2}(?:-?(?:rc|alpha|beta)\d*)?"
SNAPSHOT_LITERAL = r"(?:git:[0-9a-f]{40}|arxiv:\d{4}\.\d{4,5}v\d+|doi:10\.\d{4,9}/[a-z0-9][a-z0-9._/-]*[a-z0-9])"
VERSION_LITERAL = rf"(?:{SNAPSHOT_LITERAL}|v?{VERSION_NUMBER})"
VERSION = re.compile(rf"(?<![a-z0-9_.:-]){SNAPSHOT_LITERAL}(?![a-z0-9_-])|(?:(?<![a-z0-9_.])v|(?<![a-z0-9_.-])){VERSION_NUMBER}(?![a-z0-9_-]|\.\d)", re.I)
VERSION_LIST = re.compile(rf"`?{VERSION_LITERAL}`?(?:\s*[,，、]\s*`?{VERSION_LITERAL}`?)*", re.I)
LEGACY_MODEL_SCOPE = re.compile(rf"^适用于上游\s+`[^`\r\n]+`\s+`({VERSION_LITERAL})`\s*的[^。\r\n]+", re.I)
TEXT_SUFFIXES = set(".abs .txt .md .rst .tex .html .htm .xml .json .jsonl .yaml .yml .toml .ini .cfg .csv .tsv .log .py .sh .ipynb .cpp .cu .jl .r .m".split())
BLOCK_TAGS = set("p div section article br li tr h1 h2 h3 h4 pre".split())
SKIP_DIRS = {"__pycache__", "node_modules", "venv", "checkpoints", "weights"}
MAX_BYTES = 16 * 1024 * 1024
PDF_PAGES = 60


def name_key(name):
    return re.sub(r"[\s_-]+", "", name.casefold())


def mention_pattern(name, model=False):
    pattern = r"[\s_-]*".join(re.escape(part) for part in re.split(r"[\s_-]+", name))
    suffix = r"(?:(?![a-z0-9_-])|(?=[-@]v\d+\.\d))" if model else r"(?![a-z0-9_-])"
    return rf"(?<![a-z0-9_-]){pattern}{suffix}"


def mention(name, text, model=False):
    if re.search(r"[^\x00-\x7f]", name):
        return name.casefold() in text.casefold()
    return bool(re.search(mention_pattern(name, model), text, re.I))


def model_is_example(model, text, domain=None):
    aliases = (model, *MODEL_ALIASES.get((domain, model), ()))
    mentions = [match for alias in aliases for match in re.finditer(mention_pattern(alias, model=True), text, re.I)]
    return bool(mentions) and all(
        EXAMPLE_CUE.search(text[:match.start()]) or re.match(r"[`”\s]*为例", text[match.end():])
        for match in mentions
    )


def domain_argument(value):
    if name_key(value) in {"general", "通用"}:
        return "general"
    for domain, aliases in DOMAINS.items():
        if name_key(value) in {name_key(alias) for alias in (domain, *aliases)}:
            return domain
    raise argparse.ArgumentTypeError(f"unknown domain: {value!r}")


def checked_path(root, relative):
    candidate = root
    for part in Path(relative).parts:
        if part in {"..", "/"} or (candidate.exists() and not candidate.is_dir()):
            raise ValueError(f"invalid target path: {relative}")
        candidate = candidate / part
        if candidate.is_symlink():
            raise ValueError(f"symlink in target path: {relative}")
    return candidate


def version_key(value):
    return value.lower().removeprefix("v")


def covered_versions(content):
    from knowledge_merge import FENCE, bounds, headings, source_heading

    scope = bounds(content, ("适用范围",), required=False)
    if scope:
        body = content[scope[1]:scope[2]].strip()
    else:
        first = next((start for level, _, start, _ in headings(content) if level == 2), len(content))
        body = content[:first].strip()
    versions = set()
    fence = None
    for line in body.splitlines():
        marker = FENCE.fullmatch(line)
        if fence:
            if marker and marker[1].startswith(fence) and not marker[2].strip():
                fence = None
        elif marker:
            fence = marker[1]
        elif re.match(r"^ {0,3}#{3,6}\s", line):
            break
        elif match := re.fullmatch(r"(?:- )?适用版本[：:]\s*(.+)", line):
            if VERSION_LIST.fullmatch(match[1]):
                versions.update(version_key(version.group()) for version in VERSION.finditer(match[1]))
    legacy = LEGACY_MODEL_SCOPE.match(body)
    if legacy and not re.search(r"不适用|不支持|仅推理|未经核实|尚未核实|未验证", legacy[0]):
        versions.add(version_key(legacy[1]))
    sources = bounds(content, (source_heading("model", content),), required=False)
    if sources:
        fence = None
        for line in content[sources[1]:sources[2]].splitlines():
            marker = FENCE.fullmatch(line)
            if fence:
                if marker and marker[1].startswith(fence) and not marker[2].strip():
                    fence = None
            elif marker:
                fence = marker[1]
            elif match := re.fullmatch(r"- 知识适用版本[：:]\s*(.+)", line):
                if VERSION_LIST.fullmatch(match[1]):
                    versions.update(version_key(version.group()) for version in VERSION.finditer(match[1]))
    return versions


def model_matches(root, domains, text, explicit):
    matches = []
    for domain in domains:
        directory = checked_path(root, f"{domain}/models")
        if not directory.is_dir():
            continue
        for model in sorted(directory.iterdir()):
            metadata = model / "metadata.json"
            if model.is_symlink() or metadata.is_symlink() or not metadata.is_file():
                continue
            try:
                data = json.loads(metadata.read_text(encoding="utf-8"))
            except (OSError, UnicodeError, ValueError):
                continue
            if not isinstance(data, dict) or data.get("type") != "model" or not isinstance(data.get("domain"), str):
                continue
            try:
                recorded_domain = domain_argument(data["domain"])
            except argparse.ArgumentTypeError:
                continue
            if recorded_domain != domain:
                continue
            aliases = (model.name, data.get("name"), *MODEL_ALIASES.get((domain, model.name), ()))
            if any(isinstance(alias, str) and alias and (
                name_key(alias) == name_key(text) if explicit else mention(alias, text, model=True)
            ) for alias in aliases):
                matches.append((domain, model.name))
    return matches


def locate(args):
    def unresolved(reason, **extra):
        return {"status": "unresolved", "reason": reason, **extra}

    try:
        root = args.assets.expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        return unresolved("invalid_assets_root")
    if not root.is_dir() or not any((root / domain).is_dir() for domain in ASSET_DOMAINS):
        return unresolved("invalid_assets_root")
    if (args.scope not in (None, *SCOPES) or args.domain not in (None, *ASSET_DOMAINS)
            or any(topic not in TOPICS for topic in args.topic or ())
            or any(document not in DOCUMENTS for document in args.document or ())):
        return unresolved("invalid_target_identifier")
    text = args.request
    domains = [args.domain] if args.domain else [
        domain for domain, aliases in DOMAINS.items()
        if any(mention(alias, text) for alias in (domain, *aliases))
    ]
    scope = args.scope
    if args.model and scope in {"common", "domain"}:
        return unresolved("conflicting_scope_and_model")
    if not scope:
        cues = [name for name, detected in (
            ("common", COMMON_CUE.search(text)),
            ("domain", DOMAIN_CUE.search(text)),
            ("model", MODEL_CUE.search(text) or args.document or args.model),
        ) if detected]
        if len(cues) > 1:
            return unresolved("ambiguous_scope", domains=domains)
        scope = cues[0] if cues else None
    if (scope in {"common", "domain"} and args.document) or (scope == "model" and args.topic):
        return unresolved("option_does_not_match_scope", scope=scope)
    if (scope == "common" and args.domain not in {None, "general"}) or (scope == "domain" and args.domain == "general"):
        return unresolved("conflicting_scope_and_domain", scope=scope, domain=args.domain)
    try:
        if scope == "domain" and not args.scope:
            named = model_matches(root, ASSET_DOMAINS, text, False)
            if any(not model_is_example(model, text, domain) for domain, model in named):
                if "领域通用" in text:
                    return unresolved("ambiguous_scope", domains=domains)
                scope = "model"
        matches = [] if scope in {"common", "domain"} else model_matches(root, domains or ASSET_DOMAINS, args.model or text, bool(args.model))
        if not scope and domains:
            matches = [(domain, model) for domain, model in matches if not model_is_example(model, text, domain)]
        if scope not in {"common", "domain"} and domains and not matches:
            outside = model_matches(root, [domain for domain in ASSET_DOMAINS if domain not in domains], args.model or text, bool(args.model))
            if not scope:
                outside = [(domain, model) for domain, model in outside if not model_is_example(model, text, domain)]
            if outside:
                return unresolved("model_domain_mismatch", domains=domains,
                                  candidates=[f"{domain}/models/{model}" for domain, model in outside])
        if scope == "model" or matches:
            if args.topic:
                return unresolved("option_does_not_match_scope", scope="model")
            if len(matches) != 1:
                candidates = [f"{domain}/models/{model}" for domain, model in matches]
                return unresolved("ambiguous_model" if matches else "model_not_found", scope="model", candidates=candidates)
            domain, model = matches[0]
            documents = args.document or (
                DOCUMENTS if COMPLETE_MODEL_CUE.search(text) or (TUNING_CUE.search(text) and TRAINING_CUE.search(text))
                else ("optimization",) if TUNING_CUE.search(text) else ("training",)
            )
            targets = [dict(document=document, relative_path=f"{domain}/models/{model}/{document}.md")
                       for document in dict.fromkeys(documents)]
            result = dict(scope="model", domain=domain, model=model)
        else:
            if not scope:
                if args.domain == "general" or (not domains and COMMON_HINT.search(text)):
                    scope = "common"
                elif args.topic and domains:
                    scope = "domain"
                else:
                    return unresolved("scope_not_identified" if domains else "domain_not_identified", domains=domains)
            if scope == "common":
                domain = "general"
            elif len(domains) == 1:
                domain = domains[0]
            else:
                return unresolved("ambiguous_domain" if domains else "domain_not_identified", domains=domains)
            if not checked_path(root, domain).is_dir():
                return unresolved("domain_not_in_assets", domain=domain)
            targets = [dict(topic=topic, relative_path=f"{domain}/training/{topic}/knowledge.md",
                            metadata_path=f"{domain}/training/{topic}/metadata.json")
                       for topic in dict.fromkeys(args.topic or TOPICS)]
            result = dict(scope=scope, domain=domain, selection_required=not bool(args.topic))
        for target in targets:
            for key in ("relative_path", "metadata_path"):
                if key not in target:
                    continue
                path = checked_path(root, target[key])
                if path.exists() and not path.is_file():
                    raise ValueError(f"not a file: {target[key]}")
                target["exists" if key == "relative_path" else "metadata_exists"] = path.is_file()
    except (ValueError, OSError) as error:
        return unresolved("unsafe_or_unreadable_target", detail=str(error))
    return {"status": "ready", "assets": str(root), "targets": targets, **result}


def recall(args):
    from knowledge_merge import LINK_DEFINITION, NAMED_REFERENCE, REFERENCE_PATH, bounds, links

    route = locate(args)
    if route["status"] != "ready":
        return {**route, "matched_resources": [], "missing": []}
    if route.get("selection_required"):
        return {**route, "status": "unresolved", "reason": "topic_required",
                "matched_resources": [], "missing": []}
    reference = getattr(args, "reference", None)
    section = getattr(args, "section", None)
    if reference and (route["scope"] != "model" or len(route["targets"]) != 1 or not REFERENCE_PATH.fullmatch(reference)):
        return {**route, "status": "unresolved", "reason": "invalid_model_reference", "matched_resources": [], "missing": []}
    requested = set()
    if route["scope"] == "model":
        version_prefix = re.compile(rf"(?:版本\s*[:：]?|\bversion\s*[:：]?|(?<![a-z0-9_-]){re.escape(route['model'])}\s+)\s*[`“]?$", re.I)
        requested = {version_key(match.group()) for match in VERSION.finditer(args.request)
                     if match.group().lower().startswith("v") or version_prefix.search(args.request[:match.start()])}
    if args.version:
        if route["scope"] != "model" or not VERSION.fullmatch(args.version):
            return {**route, "status": "unresolved", "reason": "invalid_model_version", "matched_resources": [], "missing": []}
        requested.add(version_key(args.version))
    if len(requested) > 1:
        return {**route, "status": "unresolved", "reason": "ambiguous_version", "matched_resources": [], "missing": []}

    root = Path(route["assets"])
    found = []
    missing = []
    for target in route["targets"]:
        relative = target["relative_path"]
        path = f"assets/{relative}"
        try:
            content = checked_path(root, relative).read_bytes().decode("utf-8")
        except FileNotFoundError:
            try:
                if route["scope"] != "model" or target.get("document") != "optimization" or reference:
                    raise FileNotFoundError(relative)
                folder = Path(relative).parent.as_posix()
                training = checked_path(root, f"{folder}/training.md").read_text(encoding="utf-8")
                if "references/optimization.md" not in {url.split("#")[0] for _, url in links(training)}:
                    raise FileNotFoundError(relative)
                relative = f"{folder}/references/optimization.md"
                content = checked_path(root, relative).read_text(encoding="utf-8")
                path = f"assets/{relative}"
            except (OSError, ValueError, UnicodeError):
                missing.append({"path": path, "reason": "not_found"})
                continue
        except (OSError, UnicodeError, ValueError):
            missing.append({"path": path, "reason": "unreadable"})
            continue
        if not content.strip():
            missing.append({"path": path, "reason": "empty"})
            continue
        if reference:
            try:
                if reference not in {url.split("#")[0] for _, url in links(content)}:
                    missing.append({"path": path, "reason": "reference_not_linked", "reference": reference})
                    continue
                relative = f"{Path(relative).parent.as_posix()}/{reference}"
                path = f"assets/{relative}"
                content = checked_path(root, relative).read_text(encoding="utf-8")
                if not content.strip():
                    raise ValueError("empty reference")
            except (OSError, ValueError, UnicodeError):
                missing.append({"path": path, "reason": "reference_unavailable"})
                continue
        if requested:
            try:
                if route["scope"] == "model":
                    from model_provenance import document_versions

                    versions = document_versions(root, relative, content, checked_path, covered_versions, VERSION, version_key)
                else:
                    versions = covered_versions(content)
            except ValueError:
                versions = set()
            if not requested.issubset(versions):
                missing.append({"path": path, "reason": "version_not_covered", "requested": sorted(requested),
                                "documented": sorted(versions)})
                continue
        if section:
            try:
                selector = tuple(part.strip() for part in section.split("/"))
                if len(selector) not in {1, 2} or not all(selector):
                    raise ValueError("invalid section")
                start, _, end = bounds(content, selector)
                selected = content[start:end]
                links(selected, content)
                needed = {key.casefold() for _, key in NAMED_REFERENCE.findall(selected)}
                definitions = [f"[{key}]: {url}" for key, url in LINK_DEFINITION.findall(content) if key.casefold() in needed]
                content = selected + ("\n" + "\n".join(definitions) + "\n" if definitions else "")
            except ValueError:
                missing.append({"path": path, "reason": "section_not_found", "section": section})
                continue
        model = route.get("model")
        found.append({"path": path, "name": model or target["topic"],
                      "type": "model_primitive" if model else "training_primitive", "content": content})
    status = ("partial" if missing else "success") if found else "failed"
    return {**route, "status": status, "matched_resources": found, "missing": missing}


class PageText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []
        self.hidden = False

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.hidden = True
        elif tag in BLOCK_TAGS and not self.hidden:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"}:
            self.hidden = False
        elif tag in BLOCK_TAGS and not self.hidden:
            self.parts.append("\n")

    def handle_data(self, data):
        if not self.hidden:
            self.parts.append(data)


def search_files(sources, skipped):
    def walk_error(error):
        skipped["unreadable_directory"] += 1

    for source in sources:
        if "://" in source:
            skipped["not_local_path"] += 1
            continue
        try:
            root = Path(source).expanduser().resolve(strict=True)
        except (OSError, RuntimeError, ValueError):
            skipped["source_not_found"] += 1
            continue
        if root.is_file():
            yield root
        elif root.is_dir():
            for base, folders, files in os.walk(root, onerror=walk_error):
                folders[:] = sorted(name for name in folders if not name.startswith(".") and name not in SKIP_DIRS)
                for name in sorted(files):
                    path = Path(base) / name
                    if not name.startswith(".") and not path.is_symlink() and path.is_file():
                        yield path


def normalize(text):
    return " ".join(text.split())


def read_lines(path, converter, skipped):
    suffix = path.suffix.lower()
    try:
        if path.stat().st_size > MAX_BYTES:
            skipped["file_too_large"] += 1
            return None
        if suffix == ".pdf":
            if converter:
                command = [converter, "-layout", "-l", str(PDF_PAGES), str(path), "-"]
            elif find_spec("pypdf"):
                code = ("from pypdf import PdfReader; import sys; "
                        "print('\\n'.join(page.extract_text() or '' for page in PdfReader(sys.argv[1]).pages[:int(sys.argv[2])]))")
                command = [sys.executable, "-B", "-c", code, str(path), str(PDF_PAGES)]
            else:
                skipped["pdf_extractor_unavailable"] += 1
                return None
            data = subprocess.run(command, capture_output=True, timeout=15, check=True).stdout
        else:
            data = path.read_bytes()
        if b"\0" in data:
            skipped["not_text"] += 1
            return None
        text = data.decode("utf-8-sig")
        if suffix == ".pdf" and not text.strip():
            skipped["pdf_has_no_extractable_text"] += 1
            return None
        if suffix in {".html", ".htm", ".abs"} and text.lstrip().startswith("<"):
            page = PageText()
            page.feed(text)
            page.close()
            return "".join(page.parts).splitlines(), "extracted_text_line"
        return text.splitlines(), "extracted_text_line" if suffix == ".pdf" else "line"
    except (OSError, UnicodeError, subprocess.SubprocessError):
        skipped["read_or_extract_failed"] += 1
        return None


def search(args):
    terms = list(dict.fromkeys(normalize(term).casefold() for term in args.term if term.strip()))
    if not terms:
        return {"status": "invalid_query", "hits": []}
    scanned = 0
    read = 0
    skipped = Counter()
    seen = set()
    hits = []
    limit_reached = False
    converter = shutil.which("pdftotext")
    for path in search_files(args.source, skipped):
        suffix = path.suffix.lower()
        if path in seen or (suffix not in TEXT_SUFFIXES and suffix != ".pdf" and path.name.lower() != "readme"):
            continue
        if scanned >= args.max_files:
            limit_reached = True
            break
        seen.add(path)
        scanned += 1
        extracted = read_lines(path, converter, skipped)
        if extracted is None:
            continue
        read += 1
        lines, locator = extracted
        file_terms = {term for term in terms if term in path.name.casefold()}
        all_terms = file_terms.copy()
        best = (0, 0, 0, "")
        for number, line in enumerate(lines, 1):
            candidates = [(number, normalize(line))]
            if line.strip() and number < len(lines) and lines[number].strip():
                candidates.append((number + 1, normalize(f"{line} {lines[number]}")))
            for end, fragment in candidates:
                folded = fragment.casefold()
                matches = {term for term in terms if term in folded}
                all_terms.update(matches)
                if len(matches) > best[0] or (matches and len(matches) == best[0] and number == end and best[1] != best[2]):
                    start = max(0, min(folded.find(term) for term in matches) - 70)
                    best = (len(matches), number, end, fragment[start:start + 260])
        if all_terms:
            hits.append({"path": str(path), "score": 2 * len(all_terms) + best[0],
                         "matched_terms": sorted(all_terms), "locator": locator if best[1] else "filename",
                         "line": best[1] or None, "end_line": best[2] or None, "snippet": best[3] or path.name})
    hits.sort(key=lambda hit: (-hit["score"], hit["path"]))
    return {"status": "ok" if hits else "no_hits", "files_scanned": scanned, "files_read": read, "scan_limit_reached": limit_reached,
            "skipped": dict(skipped), "matched_files": len(hits), "hits_truncated": len(hits) > args.limit, "hits": hits[:args.limit]}


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be a positive integer")
    return number


def main():
    parser = argparse.ArgumentParser(description="Search, recall and merge local training knowledge.")
    commands = parser.add_subparsers(dest="command", required=True)
    for handler in (locate, recall):
        route = commands.add_parser(handler.__name__)
        route.add_argument("--assets", required=True, type=Path)
        route.add_argument("--request", default="")
        route.add_argument("--scope", choices=SCOPES)
        route.add_argument("--domain", type=domain_argument)
        route.add_argument("--model")
        route.add_argument("--topic", action="append", choices=TOPICS)
        route.add_argument("--document", action="append", choices=DOCUMENTS)
        if handler == recall:
            route.add_argument("--version")
            route.add_argument("--section", help="Read one exact H2 or H2/H3 knowledge point")
            route.add_argument("--reference", help="Read one explicitly linked model references/<name>.md")
        route.set_defaults(handler=handler)
    query = commands.add_parser("search")
    query.add_argument("--source", action="append", required=True)
    query.add_argument("--term", action="append", required=True)
    query.add_argument("--limit", type=positive, default=12)
    query.add_argument("--max-files", type=positive, default=2000)
    query.set_defaults(handler=search)
    merge = commands.add_parser("merge")
    merge.add_argument("--assets", required=True, type=Path)
    merge.add_argument("--plan", required=True, type=Path)
    merge.add_argument("--template", type=Path)
    merge.add_argument("--apply", metavar="PREVIEW_TOKEN")
    migration = commands.add_parser("remove-model-sources", help="Preview/remove source sections from existing model training knowledge")
    migration.add_argument("--assets", required=True, type=Path)
    migration.add_argument("--apply", metavar="PREVIEW_TOKEN")
    args = parser.parse_args()
    if args.command == "merge":
        from knowledge_merge import run_merge

        result = run_merge(args, locate=locate, checked_path=checked_path, read_lines=read_lines,
                           covered_versions=covered_versions, version_pattern=VERSION, version_key=version_key)
    elif args.command == "remove-model-sources":
        from model_provenance import remove_model_sources

        result = remove_model_sources(args, checked_path, covered_versions, VERSION, version_key)
    else:
        result = args.handler(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.command in {"merge", "remove-model-sources"} and result["status"] in {"rejected", "write_failed"}:
        sys.exit(1)


if __name__ == "__main__":
    main()

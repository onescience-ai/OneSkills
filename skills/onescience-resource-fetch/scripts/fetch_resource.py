"""Resource provisioning entry point for ``onescience-resource-fetch``.

Resolves one logical resource (a dataset or a model/checkpoint bundle) to a
usable local directory through three ordered stages:

    1. explicit path   — caller gave ``--local-dir`` / ``source_dir``
    2. local probe     — unified cache, workspace data dirs, shared-store find,
                        registry record (nearest-first, no download)
    3. fetch           — ModelScope (default), HuggingFace (``--source hf``) or an
                        official direct link (``--source url``) when 1-2 miss (缺即下)

Which provider fills stage 3 is the host model's decision (see
``references/source_selection.md``): ModelScope is a solid default for its CN
reach and validated pipeline, but is *not* automatically first — a shared-store
hit always wins, and HuggingFace/an official link is chosen when the resource's
canonical or latest home is there rather than the ModelScope mirror.

Then the payload is verified (visible files / required patterns / size floor),
registered in ``~/.onescience/resource_registry.json``, and reported as a
``resource_retrieval_result`` with a ``provisioned_resources`` extension.

Usage:

    python scripts/fetch_resource.py provision --name <name> --kind dataset|model
    python scripts/fetch_resource.py search    --query <keyword> --kind dataset|model
    python scripts/fetch_resource.py probe     --name <name> --kind model
    python scripts/fetch_resource.py list

Callers should not have to know an organization name: a bare ``--name`` is
resolved through site search and *ranked* (name exactness, task-hint overlap,
popularity, trusted namespace, size), so the top candidate is fetched and the
runner-ups are retried in order. ``search`` exposes the same ranking for
task-level requests that name no resource at all.

Cache location honors ``ONESCIENCE_RESOURCE_HOME`` (default ``~/.onescience``).
Task provisioning probes the OneStore root for the resource kind and defaults
to publishing under ``<task-run-dir>/<name>``.

Exit codes: 0 = usable resource delivered; 1 = blocked/failed (reason in the
JSON); 2 = bad invocation.
"""

from __future__ import annotations

import argparse
from dataclasses import replace
import fnmatch
import json
import re
import shutil
import sys
import tarfile
import tempfile
import time
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Dict, List, Optional
from urllib.parse import unquote, urlsplit

sys.path.insert(0, str(Path(__file__).resolve().parent))

import modelscope_hub as hub          # noqa: E402
import resource_paths as rp           # noqa: E402

REPO_URL_RE = re.compile(r"modelscope\.cn/(datasets|models)/([\w.\-]+/[\w.\-]+)")
HF_URL_RE = re.compile(
    r"huggingface\.co/(datasets|models)/([\w.\-]+/[\w.\-]+)", re.IGNORECASE)
REPO_ID_RE = re.compile(r"repo[_-]?id\s*[:=]\s*[\"']?([\w.\-]+/[\w.\-]+)", re.IGNORECASE)

STATUS_SUCCESS = "success"
STATUS_PARTIAL = "partial"
STATUS_FAILED = "failed"

METHOD_EXPLICIT = "explicit_path"
METHOD_PROBE = "local_probe"
METHOD_SHARED_FIND = "shared_find"
METHOD_CACHE_HIT = "cache_hit"
METHOD_FETCH = "modelscope_fetch"
METHOD_HF_FETCH = "huggingface_fetch"
METHOD_URL_FETCH = "url_fetch"

# resolution_method -> which provider actually supplied the bytes.
PROVIDER_BY_METHOD = {
    METHOD_EXPLICIT: "explicit",
    METHOD_PROBE: "local",
    METHOD_SHARED_FIND: "shared",
    METHOD_CACHE_HIT: "cache",
    METHOD_FETCH: "modelscope",
    METHOD_HF_FETCH: "huggingface",
    METHOD_URL_FETCH: "url",
}

SOURCE_NAME_SEARCH = "name_search"
SOURCE_SEARCH_RANKED = "name_search_ranked"

# A ranked plan is only useful if a miss moves on to the next candidate, so
# every reason that means "this repo will not hand over data" is retryable.
RETRYABLE_REASONS = frozenset({
    hub.REASON_REPO_NOT_FOUND, hub.REASON_FAILED, hub.REASON_NETWORK,
    hub.REASON_AUTH, hub.REASON_EMPTY, hub.REASON_CHECKSUM,
    "verification_failed",
})
METHOD_PROBE_ONLY = "probe_only_miss"

# Logical names double as cache directory names, so they must stay single-path
# segments: no separator, no traversal, no empty.
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,79}$")


class Blocked(Exception):
    """A provisioning failure that must be reported instead of papered over."""

    def __init__(self, message: str, reason: str,
                 details: Optional[Dict[str, Any]] = None) -> None:
        super().__init__(message)
        self.reason = reason
        self.details = details or {}


# ----------------------------------------------------------------------
# repo_id inference
# ----------------------------------------------------------------------

def infer_repo_id(name: str,
                  explicit: Optional[str],
                  hints: List[str], kind: Optional[str] = None) -> tuple:
    """Return (repo_id, repo_id_source) by the documented precedence."""
    if explicit:
        return explicit, "explicit"
    for hint in hints:
        if not hint:
            continue
        m = REPO_URL_RE.search(hint)
        if m and (kind is None or m.group(1) == {"dataset": "datasets", "model": "models"}[kind]):
            return m.group(2), "card_extract"
        m = REPO_ID_RE.search(hint)
        if m:
            return m.group(1), "card_extract"
    return hub.default_repo_id(name), "default_convention"


def _brief(cands: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Compact candidate summary: enough to audit a choice, small enough to ship."""
    return [{"repo_id": c["repo_id"], "file_size": c["file_size"],
             "downloads": c["downloads"], "name_exact": c["name_exact"],
             "score": c.get("score"), "excluded": c.get("excluded")}
            for c in cands]


def _selection(cand: Dict[str, Any], ranking: Dict[str, Any]) -> Dict[str, Any]:
    """Why this repo was picked, plus what was passed over."""
    return {
        "chosen": cand["repo_id"],
        "score": cand["score"],
        "reasons": cand["reasons"],
        "name_exact": cand["name_exact"],
        "file_size": cand["file_size"],
        "downloads": cand["downloads"],
        "license": cand["license"],
        "display_name": cand["display_name"],
        "searched": ranking["queries"],
        "max_repo_bytes": ranking["max_bytes"],
        "alternatives": _brief([c for c in ranking["ranked"]
                                if c["repo_id"] != cand["repo_id"]]),
        "excluded": _brief(ranking["excluded"]),
    }


def collect_candidates(name: str, kind: str, args: argparse.Namespace,
                       warnings: List[str]) -> Dict[str, Any]:
    """Site search over the bare name plus any task-level queries, then rank.

    Merging queries is what lets a task description ("猫狗图像分类") resolve a
    repo sharing no literal with the requested logical name.
    """
    queries: List[str] = [name]
    for extra in (getattr(args, "search_query", None) or []):
        if extra and extra not in queries:
            queries.append(extra)

    merged: List[Dict[str, Any]] = []
    seen = set()
    errors: List[str] = []
    trace: List[Dict[str, Any]] = []
    for query in queries:
        outcome = hub.search_candidates_expanded(
            query, kind, page_size=args.search_page_size)
        trace.extend(outcome["queries_tried"])
        if outcome["status"] != "ok":
            errors.append("%s: %s" % (query, outcome["error"]))
            continue
        for cand in outcome["candidates"]:
            if cand["repo_id"] in seen:
                continue
            seen.add(cand["repo_id"])
            merged.append(cand)

    hints = list(getattr(args, "task_hint", None) or []) + queries[1:]
    max_bytes = hub.auto_max_bytes(getattr(args, "max_repo_bytes", None))
    ranking = hub.rank_candidates(
        merged, name, hints=hints, max_bytes=max_bytes,
        keep_auth=bool(getattr(args, "allow_gated", False)))
    ranking["queries"] = queries
    ranking["search_trace"] = trace
    ranking["search_errors"] = errors
    ranking["max_bytes"] = max_bytes
    return ranking


def plan_repos(name: str, kind: str, args: argparse.Namespace,
               warnings: List[str]) -> List[Dict[str, Any]]:
    """Ordered stage-3 attempts: ``[{repo_id, repo_id_source, selection}]``.

    Precedence stays documented — explicit, resource-card extraction, the
    OneScience/<name> convention — and when the convention does not exist the
    bare name gets a ranked site search instead of a refusal. Several same-named
    repos no longer block: the best-scoring one is tried first and the rest are
    kept as fallbacks, with the scoring reasons reported. ``--strict-name``
    restores the old "unique exact match or repo_ambiguous" behaviour for
    callers who want to choose themselves.
    """
    repo_id, source = infer_repo_id(name, args.repo_id, args.repo_hint, kind)
    if source != "default_convention" or args.no_name_search:
        return [{"repo_id": repo_id, "repo_id_source": source, "selection": None}]

    exists = hub.repo_exists(repo_id, kind)
    if exists is True:
        return [{"repo_id": repo_id, "repo_id_source": source, "selection": None}]
    if exists is None:
        warnings.append("默认仓库 %s 的存在性未能确认（接口不可达或超时），直接按该 repo_id 尝试下载" % repo_id)
        return [{"repo_id": repo_id, "repo_id_source": source, "selection": None}]

    ranking = collect_candidates(name, kind, args, warnings)
    ranked, excluded = ranking["ranked"], ranking["excluded"]
    if ranking["search_errors"]:
        warnings.append("站内检索不可用（%s），仍按 %s 尝试下载"
                        % ("; ".join(ranking["search_errors"])[:160], repo_id))
    if not ranked:
        if excluded:
            raise Blocked(
                "'%s' 检索到候选但都不可自动选用（%s）"
                % (name, "/".join(sorted({c["excluded"] for c in excluded}))),
                hub.REASON_NO_CANDIDATE,
                {"tried_repo_id": repo_id, "searched": ranking["queries"],
                 "candidates": _brief(excluded)},
            )
        return [{"repo_id": repo_id, "repo_id_source": source, "selection": None}]

    exact = [c for c in ranked if c["name_exact"]]
    limit = max(1, int(args.candidate_attempts))

    if args.strict_name:
        if len(exact) == 1:
            warnings.append("默认仓库 %s 不存在，按站内检索改用 %s"
                            % (repo_id, exact[0]["repo_id"]))
            return [{"repo_id": exact[0]["repo_id"],
                     "repo_id_source": SOURCE_NAME_SEARCH,
                     "selection": _selection(exact[0], ranking)}]
        if len(exact) > 1:
            raise Blocked(
                "'%s' 在 ModelScope 上匹配到多个同名仓库，--strict-name 下不代作选择" % name,
                hub.REASON_AMBIGUOUS,
                {"tried_repo_id": repo_id, "candidates": _brief(exact),
                 "default_repo_id_missing": True},
            )
        warnings.append("站内检索没有逐字同名仓库，仍按 %s 尝试下载" % repo_id)
        return [{"repo_id": repo_id, "repo_id_source": source, "selection": None}]

    plan: List[Dict[str, Any]] = []
    for cand in ranked[:limit]:
        plan.append({
            "repo_id": cand["repo_id"],
            "repo_id_source": (SOURCE_NAME_SEARCH if cand["name_exact"]
                               else SOURCE_SEARCH_RANKED),
            "selection": _selection(cand, ranking),
        })
    if len(ranked) > limit:
        warnings.append("检索到 %d 个可选候选，按打分只试前 %d 个；要放宽用 --candidate-attempts"
                        % (len(ranked), limit))
    if exact:
        warnings.append("默认仓库 %s 不存在，按站内检索择优改用 %s"
                        % (repo_id, plan[0]["repo_id"]))
    else:
        warnings.append("没有逐字同名仓库，按任务语义与热度择优选用 %s" % plan[0]["repo_id"])
    return plan


# ----------------------------------------------------------------------
# Stage 1 / 2: resolution without network
# ----------------------------------------------------------------------

def resolve_local(name: str,
                  kind: str,
                  local_dir: Optional[str],
                  extra_probe_paths: List[str],
                  domain: Optional[str] = None,
                  shared_roots: Optional[List[str]] = None,
                  find_shared: bool = False) -> Optional[Dict[str, Any]]:
    if local_dir:
        cand = Path(local_dir).expanduser()
        stats = rp.dir_stats(cand) if cand.is_dir() else {"files": 0, "bytes": 0}
        if stats["files"] == 0:
            raise Blocked(
                f"explicit source_dir has no visible file: {cand}",
                "explicit_path_empty",
                {"path": str(cand)},
            )
        return {"path": str(cand), "method": METHOD_EXPLICIT, **stats}

    for probe in rp.probe_candidates(name, kind, extra_probe_paths, domain):
        if probe["usable"]:
            # A hit on the unified cache directory is a cache hit, not just some
            # local file: callers use that label to decide whether a refresh or a
            # re-download is warranted.
            hit_cache = probe["path"] == str(rp.cache_dir_for(name, kind).resolve())
            return {"path": probe["path"],
                    "method": METHOD_CACHE_HIT if hit_cache else METHOD_PROBE,
                    "files": probe["files"], "bytes": probe["bytes"]}

    # Shared-store find: a bounded, read-only name search across the site's
    # pre-seeded shared roots. Nearest-first — a copy that already exists on a
    # shared volume beats any download, so it runs before stage 3. Opt-in via
    # --find-shared / --shared-root / ONESCIENCE_SHARED_ROOTS.
    if find_shared or shared_roots:
        for hit in rp.find_shared(name, extra_roots=shared_roots):
            return {"path": hit["path"], "method": METHOD_SHARED_FIND,
                    "files": hit["files"], "bytes": hit["bytes"],
                    "shared_root": hit["root"]}
    return None


# ----------------------------------------------------------------------
# Verification
# ----------------------------------------------------------------------

def verify(path: str,
           required_patterns: List[str],
           min_files: int,
           min_bytes: int) -> Dict[str, Any]:
    root = Path(path)
    files = {p.relative_to(root).as_posix(): p.stat().st_size for p in rp.visible_files(root)}
    return verify_files(files, required_patterns, min_files, min_bytes)


def verify_files(files, required_patterns, min_files, min_bytes):
    total_bytes = sum(files.values())

    checks: List[Dict[str, Any]] = []
    checks.append({
        "check": "populated",
        "passed": len(files) >= max(min_files, 1),
        "detail": f"{len(files)} visible file(s), >= {max(min_files, 1)} required",
    })
    if min_bytes > 0:
        checks.append({
            "check": "size_floor",
            "passed": total_bytes >= min_bytes,
            "detail": f"{total_bytes} bytes, floor {min_bytes}",
        })
    for pattern in required_patterns:
        hit = any(fnmatch.fnmatch(n, pattern)
                  or fnmatch.fnmatch(n.split("/")[-1], pattern) for n in files)
        checks.append({
            "check": f"required_file:{pattern}",
            "passed": hit,
            "detail": "matched" if hit else f"no visible file matches {pattern}",
        })

    passed = all(c["passed"] for c in checks)
    return {
        "passed": passed,
        "files": len(files),
        "bytes": total_bytes,
        "checks": checks,
        "failures": [c["check"] for c in checks if not c["passed"]],
    }


# ----------------------------------------------------------------------
# Provisioning
# ----------------------------------------------------------------------

def validate_name(name: str) -> str:
    if not NAME_RE.match(name):
        raise Blocked(
            f"unsafe resource name '{name}': use a single path segment matching "
            "[A-Za-z0-9][A-Za-z0-9._-] (no '/', '\\', or '..')",
            "invalid_resource_name",
        )
    return name


def _provider_for(method: str) -> str:
    return PROVIDER_BY_METHOD.get(method, "unknown")


def _provider_name(source: str) -> str:
    return {"modelscope": "ModelScope", "hf": "HuggingFace",
            "url": "官网直链"}.get(source, source or "ModelScope")


def _stage3_plan(name: str, kind: str, args: argparse.Namespace,
                 warnings: List[str]) -> List[Dict[str, Any]]:
    """Where stage 3 should fetch from, given the chosen provider.

    ModelScope keeps the full infer→search→rank plan; HuggingFace and the
    official direct link are single-target (the model already decided the exact
    repo / URL after weighing the selection dimensions).
    """
    if args.source == "hf":
        return [{"repo_id": _hf_repo_id(name, args),
                 "repo_id_source": "explicit", "selection": None}]
    if args.source == "url":
        if not getattr(args, "source_url", None):
            raise Blocked(
                "官网直链取源需要 --source-url <http(s) 链接>",
                hub.REASON_BAD_LINK, {"name": name, "provider": "url"})
        return [{"repo_id": args.source_url,
                 "repo_id_source": "explicit", "selection": None}]
    return plan_repos(name, kind, args, warnings)


def _stage3_fetch(name: str, kind: str, cache_dir: Path,
                  step: Dict[str, Any],
                  args: argparse.Namespace, work: Optional[Path] = None):
    """Call the backend for the chosen provider; all share cache primitives."""
    work = work or rp.work_dir_for(name, kind)
    download_files = getattr(args, "download_file", [])
    filters = {"allow_patterns": download_files} if download_files else {}
    if args.source == "hf":
        return hub.fetch_hf(
            name=name, cache_dir=cache_dir, repo_id=step["repo_id"],
            repo_type=kind, revision=args.revision,
            repo_id_source=step["repo_id_source"], work_dir=work,
            endpoint=getattr(args, "hf_endpoint", None), **filters)
    if args.source == "url":
        url_options = {"download_name": args.download_name} if getattr(args, "download_name", None) else {}
        return hub.fetch_url(
            name=name, cache_dir=cache_dir, url=step["repo_id"],
            repo_type=kind, max_bytes=hub.auto_max_bytes(args.max_repo_bytes),
            repo_id_source=step["repo_id_source"], work_dir=work, **url_options)
    return hub.fetch(
        name=name, cache_dir=cache_dir, repo_id=step["repo_id"],
        repo_type=kind, revision=args.revision,
        allow_git_lfs_fallback=args.allow_git_lfs_fallback,
        repo_id_source=step["repo_id_source"], work_dir=work, **filters)


TASK_RECEIPT = ".onescience-resource.json"
GENERIC_NAMES = {"data", "dataset", "datasets", "model", "models", "weights",
                 "checkpoint", "checkpoints", "best_model.pth", "checkpoint.pt", "model.safetensors"}


def task_resource_names(name, kind, args, repo_id=None):
    """Keep transport identity separate from names used to locate local copies."""
    names = {}
    if args.source == "modelscope" and not repo_id:
        inferred, source = infer_repo_id(name, args.repo_id, args.repo_hint, kind)
        if source != "default_convention":
            repo_id = inferred
    elif args.source == "hf" and not repo_id:
        repo_id = args.hf_repo
        if not repo_id:
            repo_type = "datasets" if kind == rp.KIND_DATASET else "models"
            for hint in args.repo_hint:
                match = HF_URL_RE.search(hint)
                if match and match[1].lower() == repo_type:
                    repo_id = match[2]
                    break
    if repo_id and args.source != "url":
        names[repo_id] = "repository_path"
        names[repo_id.rsplit("/", 1)[-1]] = "repository_name"
    names.setdefault(name, "resource_name")
    for alias in getattr(args, "local_alias", ()):
        names.setdefault(alias, "documented_alias")
    if args.source == "url" and args.source_url:
        basename = PurePosixPath(unquote(urlsplit(args.source_url).path)).name
        names.setdefault(basename, "url_filename")
    if getattr(args, "download_name", None):
        names[args.download_name] = "download_name"
    for path in args.download_file:
        names.setdefault(path, "download_file")
        names.setdefault(PurePosixPath(path).name, "download_file")
    safe_names = {}
    for alias, source in names.items():
        if (all(NAME_RE.fullmatch(part) for part in alias.split("/"))
                and alias.lower() not in GENERIC_NAMES):
            safe_names[alias] = source
    return repo_id or args.source_url, safe_names


def read_task_receipt(path):
    try:
        receipt = json.loads((path / TASK_RECEIPT).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}
    return receipt if isinstance(receipt, dict) else {}


def inspect_task_archive(path, args):
    with hub.archive_files(path) as members:
        files = {}
        for name, size, _ in members:
            if not hub.archive_member_path(name):
                raise Blocked("archive contains an invalid path", "verification_failed")
            member = PurePosixPath(name)
            if not any(part.startswith(".") for part in member.parts):
                files[member.as_posix()] = size
    report = verify_files(files, args.required_file, args.min_files, args.min_bytes)
    roots = {PurePosixPath(name).parts[0] for name in files}
    prefix = None
    if not report["passed"] and len(roots) == 1 and all("/" in name for name in files):
        prefix = next(iter(roots))
        report = verify_files({name.split("/", 1)[1]: size for name, size in files.items()},
                              args.required_file, args.min_files, args.min_bytes)
    return report, prefix


def task_candidate(path, method, alias, expected_repo, args, probe):
    if not path.exists():
        probe["outcome"] = "missing"
        return None
    receipt = read_task_receipt(path) if path.is_dir() else {}
    if method == METHOD_CACHE_HIT:
        if (not path.is_dir() or receipt.get("content_digest") != rp.content_digest(path)
                or receipt.get("revision") != args.revision
                or receipt.get("download_files", []) != args.download_file
                or receipt.get("source") != args.source
                or (expected_repo is not None and receipt.get("repo_id") != expected_repo)):
            probe["outcome"] = "receipt_mismatch"
            return None
    elif (receipt.get("source") not in (None, args.source)
          or (expected_repo and receipt.get("repo_id") not in (None, expected_repo))):
        probe["outcome"] = "identity_mismatch"
        return None
    elif args.revision and (receipt.get("revision") or args.shared_revision) != args.revision:
        probe["outcome"] = "revision_unverified"
        return None

    archive = path.is_file() and hub._looks_like_archive(path)
    prefix = None
    if path.is_dir():
        report = verify(str(path), args.required_file, args.min_files, args.min_bytes)
    elif archive:
        report, prefix = inspect_task_archive(path, args)
    elif path.is_file() and (args.required_file or args.download_file
                             or alias == getattr(args, "download_name", None)
                             or method == METHOD_EXPLICIT):
        patterns = args.required_file or args.download_file
        file_name = alias if PurePosixPath(alias).name == path.name else path.name
        report = verify_files({file_name: path.stat().st_size}, patterns, args.min_files, args.min_bytes)
    else:
        probe["outcome"] = "unsupported_candidate"
        return None
    if not report["passed"]:
        probe.update(outcome="verification_failed", verification=report)
        return None
    probe["outcome"] = "verified"
    return {"path": str(path.resolve()), "method": method, "report": report,
            "receipt": receipt, "match": probe, "archive": archive, "archive_prefix": prefix}


def probe_task_candidate(path, method, alias, source, expected_repo, args, probes, root=None):
    probe = {"path": str(path), "method": method, "matched_name": alias, "name_source": source}
    probes.append(probe)
    try:
        if root and not path.resolve().is_relative_to(root.resolve()):
            probe["outcome"] = "outside_shared_root"
            return None
        return task_candidate(path, method, alias, expected_repo, args, probe)
    except (OSError, tarfile.TarError, zipfile.BadZipFile, EOFError, Blocked) as exc:
        probe.update(outcome="unreadable" if isinstance(exc, OSError) else "verification_failed", error=str(exc))
        return None


def task_local(name, kind, dest, args, probes, repo_id=None):
    expected_repo, names = task_resource_names(name, kind, args, repo_id)
    shared = rp.SHARED_ROOTS[kind]
    try:
        shared.stat()
        if not shared.is_dir():
            probes.append({"path": str(shared), "outcome": "not_directory"})
            shared = None
    except FileNotFoundError:
        probes.append({"path": str(shared), "outcome": "missing_root"})
        shared = None
    except OSError as exc:
        probes.append({"path": str(shared), "outcome": "unreadable", "error": str(exc)})
        shared = None
    if shared:
        documented_paths = {alias for alias in args.local_alias if "/" in alias and alias in names}
        exact_paths = ((shared / alias, alias) for alias in names if alias in documented_paths)
        exact_names = ((shared / alias, alias) for alias in names if alias not in documented_paths)
        for matches in (exact_paths, exact_names, rp.task_shared_matches(shared, names, max_depth=1),
                        rp.task_shared_matches(shared, names, min_depth=2)):
            hits = {}
            for path, alias in matches:
                hit = probe_task_candidate(path, METHOD_SHARED_FIND, alias, names[alias],
                                           expected_repo, args, probes, root=shared)
                if hit:
                    hits.setdefault(hit["path"], hit)
            if hits:
                identified = [hit for hit in hits.values()
                              if expected_repo and hit["receipt"].get("repo_id") == expected_repo]
                best = identified or list(hits.values())
                if len(best) != 1:
                    raise Blocked("multiple verified shared paths match this resource",
                                  "shared_resource_ambiguous", {"probed": probes, "candidates": list(hits)})
                best[0]["match"]["outcome"] = "hit"
                return best[0]
    task_dir = Path(args.task_run_dir).expanduser().resolve()
    old_root = task_dir / ("data" if kind == rp.KIND_DATASET else "weights")
    old_default = old_root / ("raw" if kind == rp.KIND_DATASET else "pretrained")
    primary_paths = (dest, old_default / name, old_root / name)
    local_paths = dict.fromkeys(primary_paths, name)
    for directory in (dest.parent, old_default, old_root):
        for alias in names:
            local_paths.setdefault(directory / alias, alias)
    for raw in args.extra_probe_path:
        path = Path(raw).expanduser()
        path = path if path.is_absolute() else task_dir / path
        local_paths.setdefault(path, path.name)
    for path, alias in local_paths.items():
        if path not in primary_paths and expected_repo is None:
            continue
        root = dest.parent if path.parent == dest.parent else task_dir
        hit = probe_task_candidate(path, METHOD_CACHE_HIT, alias, "task_receipt",
                                   expected_repo, args, probes, root=root)
        if hit:
            hit["match"]["outcome"] = "hit"
            return hit
    return None


def stage_task_resource(name, kind, dest, step, args):
    """Verify a temporary download before publishing it to the task directory."""
    scope = dest.parent / ".onescience" / name
    scope.mkdir(parents=True, exist_ok=True)
    with hub._fetch_lock(scope):
        existing = probe_task_candidate(dest, METHOD_CACHE_HIT, name, "task_receipt",
                                        step["repo_id"], args, [])
        if existing:
            receipt = existing["receipt"]
            return hub._cache_hit_result(
                dest, receipt["repo_id"], kind, receipt["repo_id_source"])

        with tempfile.TemporaryDirectory(dir=scope) as tmp:
            staging = Path(tmp)
            payload = staging / name
            result = _stage3_fetch(name, kind, payload, step, args, work=staging / "work")
            report = verify(str(payload), args.required_file, args.min_files, args.min_bytes)
            if not report["passed"]:
                raise Blocked(f"download failed verification for {name}",
                              "verification_failed", {"verification": report})
            receipt = {"repo_id": result.repo_id, "repo_id_source": result.repo_id_source,
                       "source": args.source, "revision": args.revision,
                       "download_files": args.download_file,
                       "content_digest": rp.content_digest(payload)}
            (payload / TASK_RECEIPT).write_text(json.dumps(receipt), encoding="utf-8")
            publish_task_resource(payload, dest, staging)
            return replace(result, local_path=str(dest))


def publish_task_resource(payload, dest, staging):
    previous = staging / ".previous"
    if dest.exists() or dest.is_symlink():
        if dest.is_symlink() or not dest.is_dir() or not read_task_receipt(dest):
            raise Blocked(f"task resource destination is already occupied: {dest}",
                          "verification_failed", {"path": str(dest)})
        dest.replace(previous)
    try:
        payload.replace(dest)
    except OSError:
        if previous.exists() or previous.is_symlink():
            previous.replace(dest)
        raise


def stage_shared_archive(resolved, dest, args):
    source = Path(resolved["path"])
    scope = dest.parent / ".onescience" / dest.name
    scope.mkdir(parents=True, exist_ok=True)
    with hub._fetch_lock(scope):
        stat = source.stat()
        origin = {"path": str(source), "size": stat.st_size, "mtime_ns": stat.st_mtime_ns}
        existing = probe_task_candidate(dest, METHOD_CACHE_HIT, dest.name, "task_receipt",
                                        None, args, [])
        if existing and existing["receipt"].get("origin") == origin:
            return {**resolved, "path": str(dest), "report": existing["report"], "archive": False}
        return extract_task_archive(resolved, dest, args, source, scope, origin)


def extract_task_archive(resolved, dest, args, source, scope, origin):
    with tempfile.TemporaryDirectory(dir=scope) as tmp:
        staging = Path(tmp)
        payload = staging / "payload"
        payload.mkdir()
        hub._extract_archive(source, payload)
        if resolved["archive_prefix"]:
            payload /= resolved["archive_prefix"]
        report = verify(str(payload), args.required_file, args.min_files, args.min_bytes)
        if not report["passed"]:
            raise Blocked("extracted shared archive failed verification", "verification_failed",
                          {"path": str(source), "verification": report})
        receipt = {**resolved["receipt"], "origin": origin, "source": args.source,
                   "revision": args.revision, "download_files": args.download_file,
                   "content_digest": rp.content_digest(payload)}
        (payload / TASK_RECEIPT).write_text(json.dumps(receipt), encoding="utf-8")
        publish_task_resource(payload, dest, staging)
    return {**resolved, "path": str(dest), "report": report, "archive": False}


def _hf_repo_id(name: str, args: argparse.Namespace) -> str:
    """Resolve a HuggingFace ``org/name`` from --hf-repo or an HF page link.

    HuggingFace has no implicit single-namespace fallback, so without an
    explicit repo or an ``huggingface.co/...`` hint the caller must supply one
    rather than have a repo name guessed.
    """
    if getattr(args, "hf_repo", None):
        return args.hf_repo
    for hint in list(getattr(args, "repo_hint", None) or []):
        m = HF_URL_RE.search(hint or "")
        if m:
            return m.group(2)
    raise Blocked(
        "HuggingFace 取源需要显式 --hf-repo <org/name>（或 --repo-hint 里给出 "
        "huggingface.co/datasets|models/<org>/<name> 链接）；不提供可猜测的默认仓库",
        hub.REASON_REPO_NOT_FOUND,
        {"name": name, "provider": "huggingface"},
    )


def provision_one(name: str,
                  kind: str,
                  args: argparse.Namespace) -> Dict[str, Any]:
    """Resolve one resource end to end; raises Blocked on unrecoverable misses."""
    name = validate_name(name)
    task_dir = getattr(args, "task_run_dir", None)
    download_name = getattr(args, "download_name", None)
    if download_name:
        validate_name(download_name)
    cache_dir = rp.cache_dir_for(name, kind)
    if task_dir:
        root = Path(getattr(args, "task_resource_dir", None) or ".").expanduser()
        cache_dir = (Path(task_dir).expanduser().resolve() / root).resolve() / name
    probes = []
    warnings: List[str] = []
    if task_dir:
        if args.local_dir:
            expected_repo, _ = task_resource_names(name, kind, args)
            path = Path(args.local_dir).expanduser()
            if not path.is_absolute():
                path = Path(task_dir).expanduser() / path
            resolved = probe_task_candidate(path, METHOD_EXPLICIT, path.name, "explicit_path",
                                            expected_repo, args, probes)
            if not resolved:
                raise Blocked("explicit resource path did not pass verification",
                              "explicit_path_empty" if not path.exists() else "verification_failed",
                              {"path": str(path), "probed": probes})
        else:
            resolved = task_local(name, kind, cache_dir, args, probes)
    else:
        if not task_dir:
            _, registry_warning = rp.registry_status()
            if registry_warning:
                warnings.append(registry_warning)
        resolved = resolve_local(name, kind, args.local_dir,
                                 args.extra_probe_path, args.domain,
                                 shared_roots=args.shared_root,
                                 find_shared=args.find_shared)

    if resolved is None and args.probe_only:
        raise Blocked(
            f"{kind} '{name}' not found locally and probe-only mode forbids download",
            "resource_missing",
            {"probed": probes if task_dir else rp.probe_candidates(
                name, kind, args.extra_probe_path, args.domain)},
        )

    fetch_details: Optional[Dict[str, Any]] = None
    selection: Optional[Dict[str, Any]] = None
    attempts: List[Dict[str, Any]] = []
    if resolved is None:
        try:
            plan = _stage3_plan(name, kind, args, warnings)
        except Blocked as exc:
            if task_dir:
                exc.details["probed"] = probes
            raise
        last: Optional[Blocked] = None
        for idx, step in enumerate(plan):
            new_names = step["repo_id_source"] in {SOURCE_NAME_SEARCH, SOURCE_SEARCH_RANKED}
            if task_dir and args.source == "url" and not download_name:
                discovered = hub.url_download_name(step["repo_id"])
                if discovered and NAME_RE.fullmatch(discovered):
                    args = argparse.Namespace(**{**vars(args), "download_name": discovered})
                    new_names = True
            if task_dir and new_names:
                resolved = task_local(name, kind, cache_dir, args, probes, repo_id=step["repo_id"])
                if resolved:
                    selection = step["selection"]
                    break
            free = rp.free_bytes(cache_dir)
            if free is not None and free < rp.MIN_FREE_BYTES:
                raise Blocked(f"insufficient free space on the cache volume: {free} bytes free",
                              hub.REASON_DISK, {"free_bytes": free, "required_bytes": rp.MIN_FREE_BYTES})
            try:
                if task_dir:
                    result = stage_task_resource(name, kind, cache_dir, step, args)
                else:
                    result = _stage3_fetch(name, kind, cache_dir, step, args)
            except (hub.FetchError, Blocked) as exc:
                last = Blocked(str(exc), exc.reason, dict(exc.details or {}))
                attempts.append({"repo_id": step["repo_id"],
                                 "repo_id_source": step["repo_id_source"],
                                 "outcome": exc.reason})
                if exc.reason not in RETRYABLE_REASONS or idx + 1 >= len(plan):
                    last.details["fetch_attempts"] = attempts
                    if task_dir:
                        last.details["probed"] = probes
                    if step["selection"]:
                        last.details["selection"] = step["selection"]
                    raise last from exc
                warnings.append("候选 %s 取不到（%s），按打分顺序改试下一个"
                                % (step["repo_id"], exc.reason))
                continue

            if result.method == "cache_hit":
                method = METHOD_CACHE_HIT
            elif args.source == "hf":
                method = METHOD_HF_FETCH
            elif args.source == "url":
                method = METHOD_URL_FETCH
            else:
                method = METHOD_FETCH
            fetch_details = result.to_dict()
            warnings.extend(result.warnings)
            report = verify(result.local_path, args.required_file,
                            args.min_files, args.min_bytes)
            attempts.append({"repo_id": step["repo_id"],
                             "repo_id_source": step["repo_id_source"],
                             "outcome": "ok" if report["passed"]
                             else "verification_failed",
                             "files": report["files"], "bytes": report["bytes"]})
            if not report["passed"] and idx + 1 < len(plan):
                warnings.append("候选 %s 落盘但未通过完整性校验（%s），改试下一个候选"
                                % (step["repo_id"], ", ".join(report["failures"])))
                fetch_details, report = None, None
                continue

            selection = step["selection"]
            resolved = {"path": result.local_path, "method": method,
                        "files": result.files, "bytes": result.bytes, "report": report}
            if not args.revision and result.method != "cache_hit":
                warnings.append("未固定 revision，取的是仓库默认版本，严格复现需显式指定")
            break

        if resolved is None:
            raise Blocked(
                f"{kind} '{name}' could not be materialized from "
                f"{_provider_name(args.source)}",
                (last or Blocked("no candidate", hub.REASON_FAILED)).reason,
                {"fetch_attempts": attempts, "selection": selection},
            )

    if resolved.get("archive") and not args.probe_only:
        resolved = stage_shared_archive(resolved, cache_dir, args)
    root = Path(resolved["path"])
    report = resolved.get("report")
    if report is None:
        report = verify(resolved["path"], args.required_file,
                        args.min_files, args.min_bytes)
    digest = rp.content_digest(root)

    if not report["passed"]:
        raise Blocked(
            f"{kind} '{name}' landed at {resolved['path']} but failed verification: "
            f"{', '.join(report['failures'])}",
            "verification_failed",
            {"local_path": resolved["path"], "verification": report,
             "fetch_attempts": attempts},
        )

    source = fetch_details or resolved.get("receipt", {})
    entry = {
        "repo_id": source.get("repo_id") if task_dir else
        source.get("repo_id") or registry_repo_id(name),
        "repo_id_source": source.get("repo_id_source", "unknown" if task_dir
                                     else "registry_or_unknown"),
        "fetch_method": (fetch_details or {}).get("method", resolved["method"]),
        "provider": _provider_for(resolved["method"]),
        "local_path": resolved["path"],
        "files": report["files"],
        "bytes": report["bytes"],
        "content_digest": digest,
        "verified": True,
        "domain": args.domain or None,
    }
    registry_key = None
    if not task_dir and not args.probe_only and not args.no_register:
        registry_key, _ = rp.registry_upsert(name, kind, entry)

    return {
        "type": f"{kind}_resource",
        "name": name,
        "kind": kind,
        "domain": args.domain or "general",
        "path": resolved["path"],
        "local_path": resolved["path"],
        "resolution_method": resolved["method"],
        "provider": _provider_for(resolved["method"]),
        "registry_key": registry_key,
        "repo_id": entry["repo_id"],
        "repo_id_source": entry["repo_id_source"],
        "selection": selection,
        "fetch_attempts": attempts or None,
        "fetch": fetch_details or {"method": resolved["method"],
                                   "note": "resolved locally, no provider call"},
        "content_digest": digest,
        "files": report["files"],
        "bytes": report["bytes"],
        "verification": report,
        "warnings": warnings,
        **({"probed": probes, "revision": args.revision, "local_match": resolved.get("match"),
            "materialization_required": bool(resolved.get("archive"))} if task_dir else {}),
        "why_matched": f"resolved by {resolved['method']}",
        "limitations": _limitations(resolved["method"], fetch_details),
    }


def registry_repo_id(name: str) -> Optional[str]:
    """repo_id recorded by an earlier fetch; never guessed for a local hit.

    A directory found by probing proves only that data exists locally, so the
    provenance stays whatever the registry recorded (or null) instead of being
    back-filled with the default OneScience/<name> convention.
    """
    for entry in rp.registry_load()["resources"].values():
        if entry.get("name") == name and entry.get("repo_id"):
            return entry["repo_id"]
    return None


def _limitations(method: str, fetch_details: Optional[Dict[str, Any]]) -> str:
    if method == METHOD_EXPLICIT:
        return "调用方显式指定路径，未校验其与 ModelScope 仓库的一致性。"
    if method == METHOD_PROBE:
        return "命中本地已有缓存，未核对版本/修订是否与需求一致。"
    if method == METHOD_CACHE_HIT:
        return "缓存命中直接复用；如需强制更新请清理缓存目录或指定 --revision。"
    if method == METHOD_SHARED_FIND:
        return ("命中共享目录中的现成副本，未联网；未核对其版本/完整性是否与权威源一致，"
                "如需最新版应改用 HuggingFace 或官网直链。")
    if fetch_details and fetch_details.get("method") == "hf":
        return ("内容来自 HuggingFace Hub 仓库；完整性仅校验可见文件数、必需文件通配与"
                "大小下界，未做语义级校验。")
    if fetch_details and fetch_details.get("method") == "url":
        return ("内容来自调用方解析的官网直链（http(s) 文件或归档包）；来源权威性由调用方"
                "负责，本技能只做可见文件/必需文件/大小下界与体积上限校验。")
    if fetch_details and fetch_details.get("method") == "git_lfs":
        return "经 Git LFS 兜底获取，未走 SDK 校验链路；完整性仅按可见文件/必需文件判定。"
    return ("内容来自 ModelScope 公开仓库；完整性仅校验可见文件数、必需文件通配与大小下界，"
            "未做语义级（字段/形状/物理量）校验。")


# ----------------------------------------------------------------------
# Result envelope
# ----------------------------------------------------------------------

def build_result(items: List[Dict[str, Any]],
                 missing: List[Dict[str, Any]],
                 query_summary: str,
                 domain: Optional[str]) -> Dict[str, Any]:
    if items and not missing:
        status = STATUS_SUCCESS
    elif items:
        status = STATUS_PARTIAL
    else:
        status = STATUS_FAILED
    result: Dict[str, Any] = {
        "status": status,
        "query_summary": query_summary,
        "detected_domain": domain or (items[0].get("domain") if items else None) or "general",
        "task_intent": "resource_provision",
        "provisioned_resources": items,
        "matched_resources": items,
        "missing_resources": missing,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    }
    if missing:
        result["blocked_reason"] = missing[0]["reason"]
        result["next_recommendation"] = missing[0]["next_recommendation"]
    return {"resource_retrieval_result": result}


RECOMMENDATIONS = {
    hub.REASON_REPO_NOT_FOUND:
        "核对 repo_id（默认约定 OneScience/<name> 未命中，站内检索也没有同名仓库），或显式提供 --repo-id / source_dir。",
    hub.REASON_AMBIGUOUS:
        "已开 --strict-name 且同名仓库不止一个：从 details.candidates 里选定后以 --repo-id 重发；去掉 --strict-name 则按打分自动择优。",
    hub.REASON_NO_CANDIDATE:
        "检索到候选但都不可自动选用（needs_auth / over_max_bytes）：配好凭据后加 --allow-gated，或放宽 --max-repo-bytes，或从 details.candidates 显式指定 --repo-id。",
    hub.REASON_AUTH:
        "该仓库需要凭据：配置 MODELSCOPE_API_TOKEN 或 ~/.modelscope/credentials 后重试（本技能不代管凭据）。",
    hub.REASON_NETWORK:
        "网络或镜像不可达：确认出网策略/代理后重试；离线环境可先 --probe-only 只做本地判定。",
    hub.REASON_DISK:
        "缓存所在卷空间不足：清理缓存，或用 ONESCIENCE_RESOURCE_HOME 把缓存根换到大盘后重试。",
    hub.REASON_CHECKSUM:
        "下载内容校验失败：删除对应缓存目录后重新拉取。",
    hub.REASON_EMPTY:
        "仓库为空或仅含元数据：确认该 repo_id 是否真的发布了数据/权重。",
    hub.REASON_BACKEND_MISSING:
        "执行环境缺少 modelscope 后端：pip install modelscope（Git LFS 兜底需另装 git-lfs）。",
    hub.REASON_SIZE:
        "直链内容超出体积上限：确认来源是否正确，或用 --max-repo-bytes 放宽上限。",
    hub.REASON_BAD_LINK:
        "官网直链不合法（只允许 http(s)）或 --source url 未给 --source-url：换成合法直链重试。",
    hub.REASON_FAILED:
        "按 details 定位后重试；持续失败则如实报告 blocked，不得改用占位数据继续。",
    "resource_missing":
        "只探测未下载：确认允许联网后去掉 --probe-only 重新 provision。",
    "shared_resource_ambiguous":
        "核对回执中的共享候选，传入已验证的 --source-dir、仓库 ID 或版本信息。",
    "explicit_path_empty":
        "用户显式给出的目录里没有可见数据文件：核对路径或改由本地探测/ModelScope 获取。",
    "verification_failed":
        "资源已落盘但完整性未达标：检查必需文件是否随仓库发布，必要时换 repo_id 或修订版本。",
    "invalid_resource_name":
        "资源名不合法（含路径分隔符或相对路径片段）：改为单个安全目录名后重试。",
}


def missing_item(name: str, kind: str, exc: Blocked) -> Dict[str, Any]:
    return {
        "name": name,
        "kind": kind,
        "reason": exc.reason,
        "message": str(exc),
        "details": exc.details,
        "suggested_repo_id": hub.default_repo_id(name),
        "next_recommendation": RECOMMENDATIONS.get(
            exc.reason, RECOMMENDATIONS[hub.REASON_FAILED]),
    }


# ----------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------

def _add_common(p: argparse.ArgumentParser) -> None:
    p.add_argument("--name", action="append", required=True,
                   help="逻辑资源名（可重复，用于一次准备多个资源）")
    p.add_argument("--kind", default=rp.KIND_DATASET, choices=list(rp.VALID_KINDS),
                   help="资源类型，对本次调用中每个 --name 都生效")
    p.add_argument("--domain", default=None)
    p.add_argument("--query-summary", dest="query_summary", default=None)


def _add_provision(p: argparse.ArgumentParser) -> None:
    p.add_argument("--task-run-dir", help="目标环境的任务运行目录")
    p.add_argument("--task-resource-dir", help="已授权的任务资源目录，相对任务运行目录或绝对路径")
    p.add_argument("--shared-revision", help="已从共享副本证据核实的版本")
    p.add_argument("--local-alias", action="append", default=[],
                   help="任务资源的已核实目录名或相对文件路径（可重复）")
    p.add_argument("--download-name", help="文档指定的下载文件名，如 curl -o 的文件名")
    p.add_argument("--download-file", action="append", default=[],
                   help="官方文档指定的下载文件或通配式（可重复）")
    p.add_argument("--source", default="modelscope",
                   choices=("modelscope", "hf", "url"),
                   help="段3 取源供应商：modelscope（默认）| hf（HuggingFace）| url（官网直链）；"
                        "由调用方按 references/source_selection.md 评估后选定")
    p.add_argument("--hf-repo", dest="hf_repo", default=None,
                   help="HuggingFace 仓库 org/name（--source hf 时必需，或由 --repo-hint 抽取）")
    p.add_argument("--source-url", dest="source_url", default=None,
                   help="官网直链 http(s) 地址（--source url 时必需），文件或归档包")
    p.add_argument("--hf-endpoint", dest="hf_endpoint", default=None,
                   help="HuggingFace endpoint 覆盖（镜像，如 https://hf-mirror.com）；缺省读 HF_ENDPOINT")
    p.add_argument("--shared-root", dest="shared_root", action="append", default=[],
                   help="共享目录根（可重复），配合 --find-shared 按名查找现成副本；也可用 ONESCIENCE_SHARED_ROOTS")
    p.add_argument("--find-shared", dest="find_shared", action="store_true",
                   help="在本地探测未命中时，对共享目录做一次有界按名 find（就近优先，命中即免下载）")
    p.add_argument("--repo-id", dest="repo_id", default=None,
                   help="显式 ModelScope repo_id（最高优先级）")
    p.add_argument("--repo-hint", dest="repo_hint", action="append", default=[],
                   help="来自资源卡/论文的文本，从中抽取 repo_id（可重复）")
    p.add_argument("--no-name-search", dest="no_name_search", action="store_true",
                   help="禁用按名检索：仅当默认约定 OneScience/<name> 命中时才下载")
    p.add_argument("--search-query", dest="search_query", action="append", default=[],
                   help="额外检索词（可重复）：资源名与仓库名不一致、或只给了任务描述时用来扩大命中面")
    p.add_argument("--task-hint", dest="task_hint", action="append", default=[],
                   help="任务描述片段（可重复）：参与候选打分，让只给任务的请求也能定向选仓")
    p.add_argument("--max-repo-bytes", dest="max_repo_bytes", type=int, default=None,
                   help="自动择优的仓库体积上限（字节）；缺省读 ONESCIENCE_RESOURCE_MAX_REPO_BYTES，再缺省 8 GiB；显式 --repo-id 不受此限")
    p.add_argument("--candidate-attempts", dest="candidate_attempts", type=int, default=3,
                   help="按打分顺序最多尝试几个候选（默认 3）")
    p.add_argument("--strict-name", dest="strict_name", action="store_true",
                   help="保守模式：只采纳逐字同名且唯一的命中，多命中报 repo_ambiguous 不代作选择")
    p.add_argument("--allow-gated", dest="allow_gated", action="store_true",
                   help="允许 gated/login_required/private 仓库进入自动择优（凭据需自备）")
    p.add_argument("--search-page-size", dest="search_page_size", type=int,
                   default=hub.SEARCH_PAGE_SIZE, help="检索接口每页条数（默认 20）")
    p.add_argument("--revision", default=None)
    p.add_argument("--local-dir", "--source-dir", dest="local_dir", default=None,
                   help="段1：调用方显式指定的本地数据目录")
    p.add_argument("--extra-probe-path", dest="extra_probe_path", action="append",
                   default=[], help="额外的本地探测目录（可重复）")
    p.add_argument("--required-file", dest="required_file", action="append",
                   default=[], help="下载后必须存在的文件通配式（可重复）")
    p.add_argument("--min-files", dest="min_files", type=int, default=1)
    p.add_argument("--min-bytes", dest="min_bytes", type=int, default=0)
    p.add_argument("--probe-only", dest="probe_only", action="store_true",
                   help="只探测不下载（只读校测/离线受限环境）")
    p.add_argument("--allow-git-lfs-fallback", dest="allow_git_lfs_fallback",
                   action="store_true")
    p.add_argument("--no-register", dest="no_register", action="store_true",
                   help="不写入 ~/.onescience/resource_registry.json")


def _emit(payload: Dict[str, Any], output: Optional[str]) -> None:
    text = json.dumps(payload, indent=2, ensure_ascii=False)
    if output:
        Path(output).write_text(text, encoding="utf-8")
    try:
        print(text)
    except UnicodeEncodeError:
        # Windows consoles may sit on a code page that cannot carry every
        # Chinese message; escaping keeps the JSON contract machine-readable
        # instead of crashing the run at the reporting step.
        print(json.dumps(payload, indent=2, ensure_ascii=True))


def cmd_provision(args: argparse.Namespace) -> int:
    conflict = _single_shot_args(args)
    if conflict:
        print(json.dumps({"error": conflict}, ensure_ascii=False), file=sys.stderr)
        return 2
    items: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    for name in args.name:
        try:
            items.append(provision_one(name, args.kind, args))
        except Blocked as exc:
            missing.append(missing_item(name, args.kind, exc))
        except OSError as exc:
            missing.append(missing_item(
                name, args.kind,
                Blocked(f"io error while provisioning {name}: {exc}", "fetch_failed")))
    payload = build_result(items, missing,
                           args.query_summary or f"provision {args.kind}: {args.name}",
                           args.domain)
    _emit(payload, args.output)
    return 0 if items and not missing else 1


def _single_shot_args(args: argparse.Namespace) -> Optional[str]:
    """Refuse per-resource arguments when several resources are requested.

    ``--local-dir`` and ``--repo-id`` name one concrete path/repository. Reusing
    them for a second ``--name`` would silently hand that resource someone
    else's data, which is worse than refusing to run.
    """
    if len(args.name) < 2:
        return None
    given = [flag for flag, value in (("--local-dir", args.local_dir),
                                      ("--repo-id", args.repo_id)) if value]
    if given:
        return (f"{given[0]} identifies a single resource; drop it or pass one "
                f"--name at a time (got {len(args.name)})")
    return None


def cmd_probe(args: argparse.Namespace) -> int:
    items: List[Dict[str, Any]] = []
    missing: List[Dict[str, Any]] = []
    for name in args.name:
        try:
            name = validate_name(name)
        except Blocked as exc:
            missing.append(missing_item(name, args.kind, exc))
            continue
        resolved = resolve_local(name, args.kind, None,
                                 args.extra_probe_path, args.domain)
        if resolved:
            items.append({
                "type": f"{args.kind}_resource",
                "name": name,
                "kind": args.kind,
                "domain": args.domain or "general",
                "path": resolved["path"],
                "local_path": resolved["path"],
                "resolution_method": resolved["method"],
                "files": resolved["files"],
                "bytes": resolved["bytes"],
                "limitations": _limitations(resolved["method"], None),
                "details": {"probed": rp.probe_candidates(
                    name, args.kind, args.extra_probe_path, args.domain)},
            })
        else:
            missing.append({
                "name": name,
                "kind": args.kind,
                "reason": "resource_missing",
                "message": f"{args.kind} '{name}' not found locally",
                "suggested_repo_id": hub.default_repo_id(name),
                "details": {"probed": rp.probe_candidates(
                    name, args.kind, args.extra_probe_path, args.domain)},
                "next_recommendation": RECOMMENDATIONS["resource_missing"],
            })
    payload = build_result(items, missing,
                           args.query_summary or f"probe {args.kind}: {args.name}",
                           args.domain)
    _emit(payload, args.output)
    return 0 if items and not missing else 1


def cmd_search(args: argparse.Namespace) -> int:
    """Rank ModelScope candidates for a keyword; no download, no cache write.

    This is the discovery half for task-level requests that name no resource:
    the caller reads the ranking, picks a repo (or accepts the top one), then
    runs ``provision --repo-id`` — or simply lets ``provision`` rank for it.
    """
    queries: List[Dict[str, Any]] = []
    for query in args.query:
        outcome = hub.search_candidates_expanded(
            query, args.kind, page_size=args.page_size)
        if outcome["status"] != "ok":
            queries.append({"query": query, "kind": args.kind,
                            "status": "unavailable", "candidates": [],
                            "excluded": [], "queries_tried":
                                outcome["queries_tried"],
                            "error": outcome["error"]})
            continue
        ranking = hub.rank_candidates(
            outcome["candidates"], query, hints=list(args.task_hint or []),
            max_bytes=hub.auto_max_bytes(args.max_repo_bytes),
            keep_auth=bool(args.allow_gated))
        queries.append({
            "query": query, "kind": args.kind, "status": "ok",
            "candidates": ranking["ranked"][:max(1, args.top)],
            "excluded": ranking["excluded"],
            "queries_tried": outcome["queries_tried"],
            "error": None,
        })

    hit = any(q["candidates"] for q in queries)
    all_ok = all(q["status"] == "ok" for q in queries)
    payload = {
        "status": STATUS_SUCCESS if hit and all_ok else (STATUS_PARTIAL if hit
                                                        else STATUS_FAILED),
        "task_intent": "resource_search",
        "query_summary": "search %s candidates for %s" % (args.kind, args.query),
        "queries": queries,
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "next_recommendation": (
            "选定候选后用 provision --name <逻辑名> --repo-id <repo_id> 物化；"
            "或直接把该关键词交给 provision --name/--search-query 让其自动择优。"
            if hit else
            "检索接口对长句只按子串匹配，脚本已自动拆词重试；仍无命中就换更短的"
            "关键词（2-6 字中文词或单个英文词）或改用 --kind 重试；"
            "两轮都无命中时如实报告 resource_plan_empty，不得改用占位数据。"),
    }
    _emit(payload, args.output)
    return 0 if hit else 1


def cmd_list(_: argparse.Namespace) -> int:
    data = rp.registry_load()
    print(json.dumps({"registry_path": str(rp.registry_path()), **data},
                     indent=2, ensure_ascii=False))
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    p_prov = sub.add_parser("provision", help="三段式解析并在缺资源时从 ModelScope 下载")
    _add_common(p_prov)
    _add_provision(p_prov)
    p_prov.add_argument("--output", default=None, help="把结果 JSON 另存到该路径")
    p_prov.set_defaults(func=cmd_provision)

    p_probe = sub.add_parser("probe", help="只读探测本地是否已有该资源")
    _add_common(p_probe)
    p_probe.add_argument("--extra-probe-path", dest="extra_probe_path",
                         action="append", default=[])
    p_probe.add_argument("--output", default=None)
    p_probe.set_defaults(func=cmd_probe)

    p_search = sub.add_parser(
        "search", help="按关键词检索 ModelScope 候选并打分排序（只读，不下载）")
    p_search.add_argument("--query", action="append", required=True,
                          help="检索词（可重复）：裸资源名或任务关键词均可")
    p_search.add_argument("--kind", default=rp.KIND_DATASET,
                          choices=list(rp.VALID_KINDS))
    p_search.add_argument("--task-hint", dest="task_hint", action="append",
                          default=[], help="任务描述片段（可重复），参与打分")
    p_search.add_argument("--top", type=int, default=8, help="返回前 N 个候选")
    p_search.add_argument("--max-repo-bytes", dest="max_repo_bytes", type=int,
                          default=None, help="体积上限；超出者列入 excluded")
    p_search.add_argument("--allow-gated", dest="allow_gated", action="store_true",
                          help="把需凭据的仓库也纳入排序")
    p_search.add_argument("--page-size", dest="page_size", type=int,
                          default=hub.SEARCH_PAGE_SIZE)
    p_search.add_argument("--output", default=None)
    p_search.set_defaults(func=cmd_search)

    p_list = sub.add_parser("list", help="打印资源注册表")
    p_list.set_defaults(func=cmd_list)

    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Read OneScience model/dataset knowledge through the official ModelScope OpenAPI.

Only metadata and README text are retrieved. See ../references/modelscope_fallback.md
for intent routing and the API documentation. Python 3.9+; optional curl transport
for hosts that restrict Python sockets but provide a managed network client.
"""
from __future__ import annotations

import argparse
import contextlib
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import socket
import ssl
import subprocess
import io
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import os


BASE_URL = "https://www.modelscope.cn/openapi/v1"
PRODUCER = "onescience-primitives/modelscope_knowledge.py"
COLLECTIONS = {"model": "models", "dataset": "datasets"}
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
TRANSPORT = "auto"


class KnowledgeError(Exception):
    def __init__(self, status, reason):
        super().__init__(reason)
        self.status = status
        self.reason = reason


def now():
    return datetime.now(timezone.utc).isoformat()


def validate_repo_id(repo_id):
    if (not re.fullmatch(r"OneScience/[\w.-]+", repo_id)
            or repo_id.split("/")[1] in (".", "..")):
        raise KnowledgeError("invalid_request", "repo_id must be OneScience/<repository-name>")
    return repo_id


def curl_response(request, timeout):
    # Pass credentials via stdin, never a shell or the process command line.
    config = "".join("header = " + json.dumps(key + ": " + value) + "\n"
                     for key, value in request.header_items())
    try:
        process = subprocess.run([
            "curl", "-L", "--silent", "--show-error", "--proto", "=https",
            "--proto-redir", "=https", "--config", "-", "--connect-timeout", str(timeout),
            "--max-time", str(timeout), "--max-filesize", str(MAX_RESPONSE_BYTES),
            "--write-out", "\n%{http_code}", request.full_url,
        ], input=config.encode("utf-8"), capture_output=True, timeout=timeout + 5)
    except FileNotFoundError:
        raise KnowledgeError("unavailable", "curl_transport_unavailable") from None
    except (OSError, subprocess.TimeoutExpired):
        raise urllib.error.URLError("curl_network_error") from None
    if process.returncode:
        raise urllib.error.URLError("curl_network_error")
    raw, separator, status = process.stdout.rpartition(b"\n")
    if not separator or not status.isdigit():
        raise KnowledgeError("unavailable", "invalid_curl_response")
    if int(status) >= 400:
        raise urllib.error.HTTPError(request.full_url, int(status), "HTTP failure", {}, io.BytesIO())
    return raw


def response_bytes(request, timeout):
    if TRANSPORT == "curl":
        return curl_response(request, timeout)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read(MAX_RESPONSE_BYTES + 1)
    except urllib.error.URLError as exc:
        if TRANSPORT == "auto" and isinstance(exc.reason, (PermissionError, ssl.SSLCertVerificationError)):
            return curl_response(request, timeout)
        raise
    except PermissionError:
        if TRANSPORT == "auto":
            return curl_response(request, timeout)
        raise urllib.error.URLError("python_network_restricted") from None


def get_json(path, timeout=15):
    headers = {"Accept": "application/json", "User-Agent": PRODUCER}
    token = os.environ.get("MODELSCOPE_API_TOKEN", "").strip()
    if token:
        headers["Authorization"] = "Bearer " + token
    request = urllib.request.Request(BASE_URL + path, headers=headers)
    for attempt in range(2):
        try:
            raw = response_bytes(request, timeout)
            if len(raw) > MAX_RESPONSE_BYTES:
                raise KnowledgeError("unavailable", "response_too_large")
            payload = json.loads(raw)
            if not isinstance(payload, dict) or payload.get("success") is not True:
                raise KnowledgeError("unavailable", "api_reported_failure")
            if not isinstance(payload.get("data"), dict):
                raise KnowledgeError("unavailable", "invalid_response_data")
            return payload
        except urllib.error.HTTPError as exc:
            code = exc.code
            if exc.fp is not None:
                exc.close()
            if code in (401, 403):
                raise KnowledgeError("auth_required", "http_%s" % code) from None
            if code == 404:
                raise KnowledgeError("not_found", "http_404") from None
            if attempt == 0 and (code == 429 or code >= 500):
                time.sleep(1)
                continue
            raise KnowledgeError("unavailable", "http_%s" % code) from None
        except (urllib.error.URLError, TimeoutError, socket.timeout):
            if attempt == 0:
                time.sleep(1)
                continue
            raise KnowledgeError("unavailable", "network_error") from None
        except (ValueError, UnicodeError):
            raise KnowledgeError("unavailable", "invalid_json_response") from None


def tokens(text):
    words = re.findall(r"[\w]+", text.casefold())
    result = set(words)
    for word in words:
        if re.search(r"[\u4e00-\u9fff]", word):
            result.update(word[i:i + 2] for i in range(len(word) - 1))
    return {word for word in result if len(word) > 1}


def search(repo_type, query, *, catalog=False, max_pages=20, limit=8, timeout=15):
    """Keyword search or paginated namespace metadata scan, never README semantics."""
    collection = COLLECTIONS[repo_type]
    rows, seen = [], set()
    complete = False
    total = None
    pages = 0
    failure = None
    for page in range(1, max_pages + 1):
        params = {"owner": "OneScience", "page_number": page, "page_size": 50}
        if not catalog:
            params["search"] = query
        try:
            payload = get_json("/" + collection + "?" + urllib.parse.urlencode(params), timeout)
            data = payload["data"]
            batch = data.get(collection)
            if not isinstance(batch, list) or not isinstance(data.get("total_count"), int):
                raise KnowledgeError("unavailable", "invalid_list_response")
            total = data["total_count"]
        except KnowledgeError as exc:
            failure = exc
            break
        pages += 1
        new_ids = 0
        for row in batch:
            if not isinstance(row, dict):
                raise KnowledgeError("unavailable", "invalid_repository_record")
            rid = row.get("id", "")
            # Server-side owner is supplemented by an exact namespace check.
            if not isinstance(rid, str) or not rid.startswith("OneScience/") or rid in seen:
                continue
            validate_repo_id(rid)
            seen.add(rid)
            new_ids += 1
            rows.append({key: row.get(key) for key in (
                "id", "display_name", "description", "tags", "tasks", "license", "last_modified")})
        if page * 50 >= total:
            complete = True
            break
        if not batch or new_ids == 0:
            # Empty/repeated pages before the reported total are incomplete.
            break

    query_tokens = tokens(query)
    def relevance(row):
        name = row["id"].partition("/")[2].casefold()
        blob = json.dumps(row, ensure_ascii=False).casefold()
        return (name == query.casefold(), query.casefold() in name,
                len(query_tokens & tokens(blob)))

    rows.sort(key=relevance, reverse=True)
    if catalog:
        rows = [row for row in rows if any(relevance(row))]
    status = "found" if rows else "not_found"
    if failure:
        status = "partial" if rows else failure.status
    elif not complete:
        status = "partial"
    return {
        "status": status, "producer": PRODUCER, "repo_type": repo_type,
        "query": query, "search_scope": "namespace_metadata" if catalog else "repository_names",
        "search_complete": complete, "pages_fetched": pages, "total_count": total,
        "repositories_scanned": len(seen), "candidates_truncated": len(rows) > limit,
        "candidates": rows[:limit], "retrieved_at": now(),
        "reason": failure.reason if failure else (None if complete else "pagination_incomplete"),
        "note": "Candidates require semantic review; keyword misses do not prove namespace absence.",
    }


def related_datasets(readme):
    """Only explicit dataset links / CLI IDs are evidence of a relationship."""
    patterns = [
        r"https?://(?:www\.)?modelscope\.cn/datasets/(OneScience/[\w.-]+)",
        r"--dataset(?:\s+|=)[\"']?(OneScience/[\w.-]+)",
    ]
    return sorted({match.rstrip(".") for pattern in patterns
                   for match in re.findall(pattern, readme)})


def readme(repo_type, repo_id, *, timeout=15, request_id=None):
    validate_repo_id(repo_id)
    collection = COLLECTIONS[repo_type]
    payload = get_json("/" + collection + "/" + urllib.parse.quote(repo_id, safe="/"), timeout)
    data = payload["data"]
    if data.get("id") != repo_id or data.get("owner") != "OneScience":
        raise KnowledgeError("unavailable", "repository_identity_mismatch")
    text = data.get("readme")
    if text is not None and not isinstance(text, str):
        raise KnowledgeError("unavailable", "invalid_readme_response")
    found = bool(text and text.strip())
    return {
        "status": "found" if found else "readme_missing", "producer": PRODUCER,
        "provider": "modelscope", "request_id": request_id or uuid.uuid4().hex,
        "repo_type": repo_type, "repo_id": repo_id,
        "source_url": "https://www.modelscope.cn/" + collection + "/" + repo_id,
        "api_url": BASE_URL + "/" + collection + "/" + repo_id,
        "api_request_id": payload.get("request_id"), "retrieved_at": now(),
        "last_modified": data.get("last_modified"), "license": data.get("license"),
        "verified_online": found, "evidence_level": "repository-readme",
        "readme_sha256": hashlib.sha256((text or "").encode("utf-8")).hexdigest() if found else None,
        "readme": text or "", "content": text or "",
        "related_datasets": related_datasets(text or ""),
        "reason": None if found else "empty_readme",
    }


def save_result(result, output_dir):
    root = Path(output_dir).resolve()
    # Runtime artifacts must not be written into an installed skill tree.
    skill_root = Path(__file__).resolve().parents[1]
    if root == skill_root or skill_root in root.parents:
        raise KnowledgeError("invalid_request", "output_dir must be outside the skill directory")
    root = root / result["request_id"]
    if result.get("repo_id"):
        root = root / COLLECTIONS[result["repo_type"]] / result["repo_id"]
    else:
        query_key = hashlib.sha256((result["search_scope"] + ":" + result["query"]).encode("utf-8")).hexdigest()[:16]
        root = root / COLLECTIONS[result["repo_type"]] / "search" / query_key
    root.mkdir(parents=True, exist_ok=True)
    if result.get("status") == "found" and "readme" in result:
        target = root / "README.md"
        target.write_bytes(result["readme"].encode("utf-8"))
        result["readme_path"] = str(target)
    receipt = root / ("readme_result.json" if result.get("operation") == "readme" or "readme" in result else "search_result.json")
    result["receipt_path"] = str(receipt)
    receipt.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def positive_int(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def run_recall(payload):
    import knowledge_fallback_gate as gate

    decision = gate.check(dict(payload, phase="recall"))
    record, requests = gate.context(payload)
    receipt_paths = []
    output_dir = gate.inside(".onescience/modelscope-knowledge", payload["root"])
    for gap_id, request in requests.items():
        receipts = []
        for repo_type in gate.repository_types(request):
            if repo_type == request["kind"] and request.get("repo_id"):
                repositories = [request["repo_id"]]
            else:
                repositories = []
                for query in dict.fromkeys([request["entity"], *request.get("aliases", [])]):
                    args = ["search", "--query", query]
                    receipt = recall_repository(args, repo_type, gap_id, payload, output_dir)
                    receipts.append(receipt)
                    repositories = [item["id"] for item in receipt.get("candidates", [])]
                    if repositories or receipt["status"] in ("auth_required", "unavailable"):
                        break
            for repo_id in repositories:
                receipts.append(recall_repository(["readme", "--repo-id", repo_id], repo_type,
                                                  gap_id, payload, output_dir))
        receipt_paths.extend(receipt["receipt_path"] for receipt in receipts)
    result = dict(record, repository_receipts=receipt_paths, online_receipts=[], coverage={})
    if requests:
        gate.repository_evidence(result, requests, payload)
    return {**decision, "context": result, "next_action": "review_modelscope" if requests else "return_local"}


def run_online(payload):
    import knowledge_fallback_gate as gate

    record, requests = gate.context(payload)
    if not record.get("remaining_gaps"):
        return gate.check(dict(payload, phase="finish"))
    gate.check(dict(payload, phase="online"))
    _, attempted = gate.online_evidence(record, requests, payload)
    updated = dict(record, online_receipts=list(record.get("online_receipts", [])))
    workdir = gate.inside(".onescience/online-knowledge", payload["root"])
    for gap_id in record["remaining_gaps"]:
        if gap_id in attempted:
            continue
        request = requests[gap_id]
        channel = request.get("online_channel", "literature")
        if channel == "structure":
            script = "structure_fetch.py"
            options = ["--formula", request["entity"]]
        elif channel == "parameter":
            script = "param_lookup.py"
            options = ["--software", request["entity"], "--calc", request["calculation"], "--live"]
        else:
            script = "lit_search.py"
            options = [request["question"]]
        process = subprocess.run(
            [sys.executable, str(gate.ONLINE_SCRIPTS[script]), *options, "--workdir", str(workdir),
             "--knowledge-context", json.dumps(record), "--gap-id", gap_id],
            capture_output=True, text=True,
        )
        if process.returncode:
            raise ValueError(f"Online retrieval failed for {gap_id}: {process.stderr.strip()[-500:]}")
        marker = json.loads(process.stdout.splitlines()[-1])
        updated["online_receipts"].append(marker["onescience_receipt"])
    gate.online_evidence(updated, requests, payload)
    return {"ok": True, "context": updated, "next_action": "review_online"}


def recall_repository(args, repo_type, gap_id, payload, output_dir):
    with contextlib.redirect_stdout(io.StringIO()) as stdout:
        status = main([*args, "--repo-type", repo_type, "--gap-id", gap_id,
                       "--session-id", payload["session_id"], "--request-id", payload["retrieval_id"],
                       "--output-dir", str(output_dir / hashlib.sha256(gap_id.encode()).hexdigest()[:16])])
    receipt = json.loads(stdout.getvalue())
    if status or not receipt.get("receipt_path"):
        raise ValueError(f"ModelScope {args[0]} failed for {gap_id}: {receipt.get('reason')}")
    return receipt


def main(argv=None):
    global TRANSPORT
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("recall", "continue", "finish"):
        command = commands.add_parser(name)
        command.add_argument("--knowledge-context", required=True)
    for name in ("search", "readme"):
        sub = commands.add_parser(name)
        sub.add_argument("--repo-type", choices=COLLECTIONS, required=True)
        sub.add_argument("--request-id", default=None, help="Unique retrieval_id shared with the request")
        sub.add_argument("--session-id", default=None, help="OpenCode session identity")
        sub.add_argument("--gap-id", action="append", default=[], help="Knowledge request ID; repeat for shared evidence")
        sub.add_argument("--timeout", type=positive_int, default=15)
        sub.add_argument("--transport", choices=("auto", "urllib", "curl"), default="auto")
        sub.add_argument("--output-dir", help="Workspace evidence directory; never the skill tree")
        if name == "search":
            sub.add_argument("--query", required=True)
            sub.add_argument("--catalog", action="store_true", help="Rank namespace metadata locally")
            sub.add_argument("--max-pages", type=positive_int, default=20)
            sub.add_argument("--limit", type=positive_int, default=8)
        else:
            sub.add_argument("--repo-id", required=True)
    args = parser.parse_args(argv)
    if args.command in ("recall", "continue", "finish"):
        import knowledge_fallback_gate as gate

        try:
            payload = gate.inline_context(args.knowledge_context)
            if args.command == "recall":
                result = run_recall(payload)
            elif args.command == "continue":
                result = run_online(payload)
            else:
                result = gate.check(dict(payload, phase="finish"))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            result = {"ok": False, "code": getattr(exc, "code", "RETRIEVAL_FAILED"), "message": str(exc)}
        print(json.dumps(result, ensure_ascii=False))
        return 0 if result["ok"] else 2
    TRANSPORT = args.transport
    request_id = args.request_id or uuid.uuid4().hex
    try:
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}", request_id):
            raise KnowledgeError("invalid_request", "invalid_request_id")
        if args.command == "search":
            query = args.query.strip()
            if not query or len(query) > 100 or args.max_pages > 60:
                raise KnowledgeError("invalid_request", "query must be 1-100 characters; max_pages <= 60")
            result = search(args.repo_type, query, catalog=args.catalog,
                            max_pages=args.max_pages, limit=args.limit, timeout=args.timeout)
        else:
            result = readme(args.repo_type, args.repo_id, timeout=args.timeout, request_id=request_id)
    except KnowledgeError as exc:
        result = {"status": exc.status, "reason": exc.reason, "producer": PRODUCER,
                  "request_id": request_id, "repo_type": args.repo_type, "verified_online": False}
    result.update(request_id=request_id, session_id=args.session_id, knowledge_ids=args.gap_id,
                  provider="modelscope", namespace="OneScience", operation=args.command)
    result.setdefault("retrieved_at", now())
    if args.command == "readme":
        result.setdefault("repo_id", args.repo_id)
        result.setdefault("source_url", "https://www.modelscope.cn/" + COLLECTIONS[args.repo_type] + "/" + args.repo_id)
    else:
        result.setdefault("query", args.query)
        result.setdefault("search_scope", "namespace_metadata" if args.catalog else "repository_names")
    try:
        # Expected misses and network/auth failures need durable receipts too.
        if args.output_dir and result["status"] != "invalid_request":
            save_result(result, args.output_dir)
    except KnowledgeError as exc:
        result.update(status=exc.status, reason=exc.reason, verified_online=False)
    except OSError:
        result.update(status="unavailable", reason="artifact_write_failed", verified_online=False)
        result.pop("receipt_path", None)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    # Expected misses/auth/network failures are data, so the skill can continue its fallback.
    return 2 if result["status"] == "invalid_request" else 0


if __name__ == "__main__":
    sys.exit(main())

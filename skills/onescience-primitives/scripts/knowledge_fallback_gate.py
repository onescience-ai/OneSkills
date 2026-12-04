#!/usr/bin/env python3
"""Shared, offline receipt checks for OpenCode and the online retrieval scripts.

The host supplies observed receipt hashes; file contents alone cannot prove a
script ran. Semantic coverage remains an explicit, excerpt-backed decision.
"""
import argparse
from datetime import datetime
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys


SKILLS = Path(__file__).resolve().parents[2]
MODEL_SCRIPT = SKILLS / "onescience-primitives/scripts/modelscope_knowledge.py"
ONLINE_SCRIPTS = {name: SKILLS / ("onescience-online-knowledge/scripts/" + name)
                  for name in ("lit_search.py", "structure_fetch.py", "param_lookup.py")}


class GateError(ValueError):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def require(condition, code, message):
    if not condition:
        raise GateError(code, message)


def timestamp(value):
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000
    except (TypeError, ValueError, AttributeError):
        return 0


def inside(file, root):
    target = (Path(root) / file).resolve()
    require(target.is_relative_to(Path(root).resolve()), "EVIDENCE_OUTSIDE_TASK", "证据必须保存在任务产物目录中。")
    return target


def latest_record(file, session_id, retrieval_id):
    try:
        lines = Path(file).read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if (isinstance(record, dict) and record.get("session_id") == session_id
                and record.get("retrieval_id") == retrieval_id
                and isinstance(record.get("knowledge_gap"), bool)):
            return record
    return None


def context(payload):
    record = payload.get("record")
    require(isinstance(record, dict) and isinstance(record.get("knowledge_gap"), bool),
            "RETRIEVAL_DECISION_REQUIRED", "先追加本轮 gaps.jsonl 检索结论。")
    require(record.get("session_id") == payload.get("session_id")
            and record.get("retrieval_id") == payload.get("retrieval_id")
            and bool(record.get("retrieval_id"))
            and timestamp(record.get("ts")) >= payload.get("started_at", 0),
            "STALE_RETRIEVAL", "检索结论必须匹配本轮 session_id、retrieval_id 和时间。")
    if not record["knowledge_gap"]:
        require(not payload.get("local_gap_seen"), "LOCAL_GAP_IMMUTABLE", "不能将本轮已确认的本地缺口改成 false。")
        return record, {}
    entries = record.get("knowledge_requests")
    require(isinstance(entries, list) and entries, "KNOWLEDGE_INTENT_REQUIRED",
            "先登记 knowledge_requests（id、kind=model|dataset|science、entity、question），再选择兜底通道。")
    requests = {}
    for entry in entries:
        require(isinstance(entry, dict) and isinstance(entry.get("id"), str) and bool(entry["id"])
                and entry.get("kind") in ("model", "dataset", "science")
                and isinstance(entry.get("entity"), str) and bool(entry["entity"].strip())
                and isinstance(entry.get("question"), str) and bool(entry["question"].strip())
                and entry["id"] not in requests,
                "KNOWLEDGE_INTENT_REQUIRED", "知识请求需有唯一 id、类型、目标实体和具体问题。")
        requests[entry["id"]] = entry
    fingerprint = [[r["id"], r["kind"], r["entity"], r["question"]] for r in entries]
    require(payload.get("requests_fingerprint", fingerprint) == fingerprint,
            "KNOWLEDGE_REQUEST_CHANGED", "本轮知识请求不能移除或改类；新需求请重新召回。")
    require(isinstance(record.get("remaining_gaps"), list)
            and all(isinstance(x, str) and x in requests for x in record["remaining_gaps"])
            and len(set(record["remaining_gaps"])) == len(record["remaining_gaps"]),
            "REMAINING_GAPS_REQUIRED", "remaining_gaps 必须列出未覆盖的 knowledge_requests ID。")
    repo_required = any(r["kind"] != "science" for r in requests.values())
    route = record.get("online_fallback")
    require(route in (("modelscope", "modelscope_then_online_knowledge") if repo_required else ("online_knowledge",)),
            "INVALID_FALLBACK_ROUTE", "兜底路线须按知识类型选择魔搭优先分支或直接在线查证分支。")
    previous = payload.get("previous_route")
    require(previous is None or route == previous or
            (previous == "modelscope" and route == "modelscope_then_online_knowledge"),
            "FALLBACK_ROUTE_REGRESSION", "本轮 online_fallback 不得回退或切换分支。")
    return record, requests


def load_receipt(file, payload):
    target = inside(file, payload["root"])
    raw = target.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    observed = payload.get("observed_receipts")
    require(observed is None or observed.get(str(target)) == digest,
            "UNOBSERVED_RECEIPT", "回执必须来自本轮宿主实际观察到的检索调用，且文件未被修改。")
    receipt = json.loads(raw)
    require(isinstance(receipt, dict) and receipt.get("request_id") == payload["retrieval_id"]
            and receipt.get("session_id") == payload["session_id"]
            and timestamp(receipt.get("retrieved_at")) >= payload.get("started_at", 0)
            and isinstance(receipt.get("knowledge_ids"), list) and receipt["knowledge_ids"],
            "INVALID_RECEIPT", "回执身份、时间或知识请求 ID 不属于本轮。")
    return str(target), receipt


def normal(value):
    return "".join(c for c in str(value).casefold() if c.isalnum())


def matches_search(receipt, request):
    return (receipt.get("operation") == "search" and receipt.get("repo_type") == request["kind"]
            and normal(receipt.get("query")) in
            [normal(x) for x in [request["entity"]] + request.get("aliases", [])])


def repository_evidence(record, requests, payload):
    files = record.get("repository_receipts", [])
    require(isinstance(files, list), "INVALID_RECEIPT", "repository_receipts 必须是路径列表。")
    receipts = [load_receipt(file, payload) for file in files]
    texts, attempted = {}, set()
    for file, receipt in receipts:
        require(receipt.get("producer") == "onescience-primitives/modelscope_knowledge.py"
                and receipt.get("provider") == "modelscope" and receipt.get("namespace") == "OneScience"
                and receipt.get("operation") in ("search", "readme")
                and receipt.get("repo_type") in ("model", "dataset")
                and receipt.get("status") in ("found", "partial", "not_found", "readme_missing", "auth_required", "unavailable"),
                "INVALID_REPOSITORY_RECEIPT", "仅接受 OneScience 魔搭检索脚本的有效尝试回执。")
        ids = receipt["knowledge_ids"]
        require(all(x in requests and requests[x]["kind"] == receipt["repo_type"] for x in ids),
                "REPOSITORY_TARGET_MISMATCH", "魔搭回执必须对应本轮知识 ID 与仓库类型。")
        if receipt["operation"] == "search":
            require(all(matches_search(receipt, requests[x]) for x in ids),
                    "REPOSITORY_TARGET_MISMATCH", "搜索词须对应目标实体或其已登记别名。")
            candidates = receipt.get("candidates", [])
            require(isinstance(candidates, list) and all(isinstance(row, dict)
                    and re.fullmatch(r"OneScience/[\w.-]+", row.get("id", "")) for row in candidates),
                    "INVALID_REPOSITORY_RECEIPT", "候选仓库必须位于 OneScience 命名空间。")
            if not candidates:
                require(receipt["status"] != "found" and (receipt["status"] != "not_found"
                        or receipt.get("search_complete") is True),
                        "INVALID_REPOSITORY_RECEIPT", "空搜索须如实记录未命中或查询限制。")
                attempted.update(ids)
            continue
        repo_id = receipt.get("repo_id", "")
        collection = {"model": "models", "dataset": "datasets"}[receipt["repo_type"]]
        require(re.fullmatch(r"OneScience/[\w.-]+", repo_id) is not None
                and repo_id.split("/")[1] not in (".", "..")
                and receipt.get("source_url") == "https://www.modelscope.cn/" + collection + "/" + repo_id,
                "REPOSITORY_TARGET_MISMATCH", "仓库身份或 canonical URL 不合法。")
        for gap_id in ids:
            req = requests[gap_id]
            names = [normal(x) for x in [req["entity"]] + req.get("aliases", [])]
            selected = any(gap_id in search["knowledge_ids"] and matches_search(search, req)
                           and any(row.get("id") == repo_id for row in search.get("candidates", []))
                           for _, search in receipts)
            require(normal(repo_id.split("/")[1]) in names or req.get("repo_id") == repo_id or selected,
                    "REPOSITORY_TARGET_MISMATCH", "README 目标须匹配实体、明确仓库 ID 或已核验搜索候选。")
        if receipt["status"] == "found":
            text = receipt.get("readme")
            require(receipt.get("verified_online") is True and isinstance(text, str) and bool(text.strip())
                    and receipt.get("readme_sha256") == hashlib.sha256(text.encode("utf-8")).hexdigest()
                    and inside(receipt.get("readme_path", ""), payload["root"]).read_bytes() == text.encode("utf-8"),
                    "INVALID_README", "README 正文、原文件与 SHA-256 必须一致。")
            texts[file] = (text, set(ids))
        else:
            require(receipt["status"] in ("not_found", "readme_missing", "auth_required", "unavailable")
                    and receipt.get("verified_online") is False and bool(receipt.get("reason")),
                    "INVALID_REPOSITORY_RECEIPT", "失败回执必须提供真实状态和原因。")
        attempted.update(ids)
    required = {key for key, request in requests.items() if request["kind"] != "science"}
    require(required <= attempted, "MODELSCOPE_FIRST_REQUIRED",
            "模型/数据集知识必须先执行魔搭 OneScience 搜索与候选 README 核验；缺少回执：" + ", ".join(sorted(required - attempted)))
    return texts


def online_evidence(record, requests, payload):
    texts, attempted = {}, set()
    files = record.get("online_receipts", [])
    require(isinstance(files, list), "INVALID_ONLINE_RECEIPT", "online_receipts 必须是路径列表。")
    for file in files:
        file, receipt = load_receipt(file, payload)
        require(receipt.get("producer") in ["onescience-online-knowledge/" + name for name in ONLINE_SCRIPTS]
                and receipt.get("status") in ("found", "not_found", "offline")
                and set(receipt["knowledge_ids"]) <= set(requests),
                "INVALID_ONLINE_RECEIPT", "在线回执必须来自本轮受支持的真实检索脚本。")
        raw = inside(receipt["result_path"], payload["root"]).read_bytes()
        require(hashlib.sha256(raw).hexdigest() == receipt.get("result_sha256"),
                "INVALID_ONLINE_RECEIPT", "在线结果与回执 hash 不一致。")
        result = json.loads(raw)
        if receipt["status"] == "found":
            # Only retrieved content (not the query or a generated summary) can
            # support coverage. Abstract/fulltext restrictions remain upstream.
            items = [item for item in result.get("items", [])
                     if item.get("verified_online") is True and item.get("source_type") != "model-prior"]
            content = [json.dumps(items, ensure_ascii=False)]
            def strings(value):
                if isinstance(value, str):
                    content.append(value)
                elif isinstance(value, dict):
                    for item in value.values():
                        strings(item)
                elif isinstance(value, list):
                    for item in value:
                        strings(item)
            for item in items:
                strings(item.get("value"))
                strings(item.get("wiki_excerpt"))
                fulltext = (item.get("value") or {}).get("fulltext_path") if isinstance(item.get("value"), dict) else None
                if fulltext:
                    target = inside(fulltext, payload["root"])
                    fulltext_bytes = target.read_bytes()
                    require(receipt.get("supporting_files", {}).get(str(target)) == hashlib.sha256(fulltext_bytes).hexdigest(),
                            "INVALID_ONLINE_RECEIPT", "全文文件须与本轮回执 hash 一致。")
                    content.append(fulltext_bytes.decode("utf-8"))
            texts[file] = ("\n".join(content), set(receipt["knowledge_ids"]))
        attempted.update(receipt["knowledge_ids"])
    return texts, attempted


def coverage(record, requests, texts):
    remaining = set(record["remaining_gaps"])
    require(record.get("fallback_resolution") in ("resolved", "partial", "unresolved")
            and (record["fallback_resolution"] == "resolved") == (not remaining),
            "INVALID_COVERAGE", "resolved 必须对应 remaining_gaps=[]；其余状态须保留具体缺口。")
    decisions = record.get("coverage", {})
    require(isinstance(decisions, dict), "INVALID_COVERAGE", "coverage 必须按知识 ID 映射证据。")
    for gap_id in set(requests) - remaining:
        decision = decisions.get(gap_id, {})
        require(isinstance(decision, dict), "INVALID_COVERAGE", "覆盖记录需提供 receipt_path 和 excerpt。")
        evidence = texts.get(decision.get("receipt_path"))
        excerpt = decision.get("excerpt")
        require(evidence and gap_id in evidence[1] and isinstance(excerpt, str)
                and bool(excerpt.strip()) and excerpt in evidence[0],
                "COVERAGE_EVIDENCE_REQUIRED", "已覆盖知识需逐项关联回执和真实内容摘录：" + gap_id)


def check(payload):
    record, requests = context(payload)
    if not requests:
        require(payload["phase"] == "execute", "NO_KNOWLEDGE_GAP", "本轮本地已覆盖，无需在线兜底。")
        return {"ok": True, "local": True}
    phase = payload["phase"]
    fingerprint = [[r["id"], r["kind"], r["entity"], r["question"]] for r in requests.values()]
    if phase == "modelscope":
        return {"ok": True, "requests_fingerprint": fingerprint}
    texts = repository_evidence(record, requests, payload)
    repo_required = any(r["kind"] != "science" for r in requests.values())
    route = record.get("online_fallback")
    if phase == "online":
        require(record.get("fallback_resolution") in ("partial", "unresolved") and record["remaining_gaps"],
                "NO_REMAINING_GAPS", "README 已覆盖请求时不得重复进入在线兜底。")
        # A previous online pass may have covered part of the request.
        extra, _ = online_evidence(record, requests, payload)
        coverage(record, requests, dict(texts, **extra))
    else:
        extra, attempted = online_evidence(record, requests, payload)
        texts.update(extra)
        coverage(record, requests, texts)
        remaining = set(record["remaining_gaps"])
        if remaining:
            require(remaining <= attempted and record.get("degraded_execution") is True
                    and isinstance(record.get("degradation_note"), str) and bool(record["degradation_note"].strip()),
                    "KNOWLEDGE_GAP_UNRESOLVED", "知识缺口仍未解决：需真实在线尝试，并明确记录降级范围及限制。")
        expected_route = ("modelscope_then_online_knowledge" if repo_required and attempted
                          else ("modelscope" if repo_required else "online_knowledge"))
        require(route == expected_route, "INVALID_FALLBACK_ROUTE", "online_fallback 必须对应实际使用的通道，不能跳过或回退。")
    return {"ok": True, "requests_fingerprint": fingerprint, "local_gap_seen": True}


def command_check(payload):
    """Parse a single Python retrieval invocation, never execute shell text."""
    command = payload["command"]
    require(not re.search(r"[\n\r`$]", command), "UNSAFE_RETRIEVAL_COMMAND", "检索命令需单独调用，不能拼接 shell 操作。")
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";&|<>")
    lexer.whitespace_split = True
    parts = list(lexer)
    require(not any(re.fullmatch(r"[;&|<>]+", part) for part in parts),
            "UNSAFE_RETRIEVAL_COMMAND", "检索命令不能拼接 shell 操作。")
    require(len(parts) >= 2 and re.fullmatch(r"python(?:3(?:\.\d+)?)?", Path(parts[0]).name),
            "INVALID_RETRIEVAL_COMMAND", "使用 python3 和实际技能脚本的绝对路径。")
    script = (Path(payload.get("command_cwd", payload["root"])) / parts[1]).resolve()
    model = script == MODEL_SCRIPT
    require(model or script in ONLINE_SCRIPTS.values(), "INVALID_RETRIEVAL_COMMAND", "只能使用实际技能目录中的检索脚本。")
    parser = argparse.ArgumentParser(add_help=False, allow_abbrev=False, exit_on_error=False)
    for flag in ("request-id", "session-id", "output-dir", "workdir", "gate-context", "repo-type", "repo-id", "query"):
        parser.add_argument("--" + flag)
    parser.add_argument("--gap-id", action="append", default=[])
    options, _ = parser.parse_known_args(parts[2:])
    def absolute(value):
        return str((Path(payload.get("command_cwd", payload["root"])) / value).resolve())
    require(options.request_id == payload["retrieval_id"] and options.session_id == payload["session_id"],
            "RETRIEVAL_ID_REQUIRED", "脚本必须携带插件给出的 --request-id 和 --session-id。")
    record, requests = context(payload)
    require(options.gap_id and set(options.gap_id) <= set(requests), "KNOWLEDGE_INTENT_REQUIRED", "用 --gap-id 指定本轮知识请求。")
    if model:
        require(len(parts) > 2 and parts[2] in ("search", "readme")
                and all(requests[x]["kind"] == options.repo_type for x in options.gap_id),
                "REPOSITORY_TARGET_MISMATCH", "魔搭请求类型须匹配 knowledge_requests。")
        require(options.output_dir, "RECEIPT_OUTPUT_REQUIRED", "魔搭尝试必须指定 --output-dir 保存回执。")
        inside(absolute(options.output_dir), payload["root"])
        phase = "modelscope"
    else:
        require(options.gate_context and inside(absolute(options.gate_context), payload["root"]) ==
                Path(payload["root"]).resolve() / ".onescience/gaps.jsonl",
                "GATE_CONTEXT_REQUIRED", "在线脚本必须携带本任务 --gate-context。")
        require(options.workdir, "RECEIPT_OUTPUT_REQUIRED", "在线检索必须指定 --workdir。")
        inside(absolute(options.workdir), payload["root"])
        require(set(options.gap_id) <= set(record["remaining_gaps"]), "GAP_SCOPE_MISMATCH", "在线检索只能消费 remaining_gaps。")
        phase = "online"
    result = check(dict(payload, phase=phase))
    result.update(producer=("onescience-primitives/" if model else "onescience-online-knowledge/") + script.name,
                  knowledge_ids=options.gap_id)
    return result


def main():
    try:
        payload = json.load(sys.stdin)
        result = command_check(payload) if payload["phase"] == "command" else check(payload)
    except (GateError, OSError, ValueError, TypeError, KeyError, argparse.ArgumentError) as exc:
        result = {"ok": False, "code": getattr(exc, "code", "INVALID_RECEIPT"), "message": str(exc)}
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())

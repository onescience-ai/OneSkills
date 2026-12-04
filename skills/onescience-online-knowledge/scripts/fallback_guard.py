"""Use the primitives receipt validator before managed online retrieval."""
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import uuid


_source = Path(__file__).resolve().parents[2] / "onescience-primitives/scripts/knowledge_fallback_gate.py"
_spec = importlib.util.spec_from_file_location("knowledge_fallback_gate", _source)
gate = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gate)


def add_arguments(parser):
    parser.add_argument("--gate-context", help="Task .onescience/gaps.jsonl; required for managed fallback")
    parser.add_argument("--request-id", help="Current retrieval_id")
    parser.add_argument("--session-id", help="Current host session")
    parser.add_argument("--gap-id", action="append", default=[], help="Remaining knowledge request ID; repeatable")


def begin(args, parser, script):
    args._fallback = None
    if not args.gate_context:
        if args.request_id or args.session_id or args.gap_id:
            parser.error("GATE_CONTEXT_REQUIRED: managed retrieval needs --gate-context, --request-id, --session-id and --gap-id")
        return
    file = Path(args.gate_context).resolve()
    root = file.parent.parent
    payload = {"phase": "online", "root": str(root), "session_id": args.session_id,
               "retrieval_id": args.request_id,
               "record": gate.latest_record(file, args.session_id, args.request_id)}
    try:
        gate.require(file == root / ".onescience/gaps.jsonl", "GATE_CONTEXT_REQUIRED", "交接路径必须是任务 .onescience/gaps.jsonl。")
        gate.check(payload)
        gate.require(args.gap_id and set(args.gap_id) <= set(payload["record"]["remaining_gaps"]),
                     "GAP_SCOPE_MISMATCH", "仅检索 remaining_gaps 中的知识 ID。")
        workdir = gate.inside(str(Path(args.workdir).resolve()), root)
        if Path(script).name == "param_lookup.py":
            gate.require(args.live, "ONLINE_ATTEMPT_REQUIRED", "受管理的参数查证需加 --live。")
    except (gate.GateError, OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(getattr(exc, "code", "INVALID_RECEIPT") + ": " + str(exc))
    # Keep each tool result immutable when another channel/retry runs later.
    args.workdir = str(workdir / args.request_id / Path(script).stem / uuid.uuid4().hex)
    args._fallback = payload


def finish(args, result_path, result, script):
    if args._fallback is None:
        return
    source = Path(result_path).resolve()
    status = "offline" if result.get("network") == "offline" else ("found" if result.get("found") else "not_found")
    receipt = {
        "producer": "onescience-online-knowledge/" + Path(script).name,
        "request_id": args.request_id, "session_id": args.session_id,
        "knowledge_ids": args.gap_id, "retrieved_at": datetime.now(timezone.utc).isoformat(),
        "status": status, "result_path": str(source),
        "result_sha256": hashlib.sha256(source.read_bytes()).hexdigest(),
        "supporting_files": {},
    }
    for item in result.get("items", []):
        value = item.get("value")
        fulltext = value.get("fulltext_path") if isinstance(value, dict) else None
        if fulltext:
            file = gate.inside(fulltext, args._fallback["root"])
            receipt["supporting_files"][str(file)] = hashlib.sha256(file.read_bytes()).hexdigest()
    target = source.parent / "retrieval_receipt.json"
    target.write_text(json.dumps(receipt, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"onescience_receipt": str(target)}, ensure_ascii=False))

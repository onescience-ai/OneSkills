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
    parser.add_argument("--knowledge-context", help="Inline JSON emitted by the primitives retrieval workflow")
    parser.add_argument("--gap-id", action="append", default=[], help="Remaining knowledge request ID; repeatable")


def begin(args, parser, script):
    args._fallback = None
    if not args.knowledge_context:
        if args.gap_id:
            parser.error("KNOWLEDGE_CONTEXT_REQUIRED: managed retrieval needs --knowledge-context and --gap-id")
        return
    try:
        payload = gate.inline_context(args.knowledge_context)
        gate.check(dict(payload, phase="online"))
        gate.require(args.gap_id and set(args.gap_id) <= set(payload["record"]["remaining_gaps"]),
                     "GAP_SCOPE_MISMATCH", "仅检索 remaining_gaps 中的知识 ID。")
        workdir = gate.inside(str(Path(args.workdir).resolve()), payload["root"])
        if Path(script).name == "param_lookup.py":
            gate.require(args.live, "ONLINE_ATTEMPT_REQUIRED", "受管理的参数查证需加 --live。")
    except (gate.GateError, OSError, ValueError, TypeError, KeyError) as exc:
        parser.error(getattr(exc, "code", "INVALID_RECEIPT") + ": " + str(exc))
    # Keep each tool result immutable when another channel/retry runs later.
    args.workdir = str(workdir / payload["retrieval_id"] / Path(script).stem / uuid.uuid4().hex)
    args._fallback = payload


def finish(args, result_path, result, script):
    if args._fallback is None:
        return
    source = Path(result_path).resolve()
    status = "offline" if result.get("network") == "offline" else ("found" if result.get("found") else "not_found")
    receipt = {
        "producer": "onescience-online-knowledge/" + Path(script).name,
        "request_id": args._fallback["retrieval_id"], "session_id": args._fallback["session_id"],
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

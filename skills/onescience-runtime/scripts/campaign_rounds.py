"""Immutable research rounds and declared data exposures within one budget.

Only experiment_ledger writes these records. Sample provenance is supplied by
the data owner; this module checks manifests and recorded overlap, not data IO.
"""
import copy
import hashlib
import json
from pathlib import Path


INITIAL_ROUND = "initial"
RUNTIME_OWNERS = {"onescience-trainer", "onescience-infer", "onescience-runtime"}


def identity(campaign):
    value = campaign.get("round_id", INITIAL_ROUND)
    if not isinstance(value, str) or not value.strip():
        raise ValueError("round_id must be nonempty text")
    return value


def round_for(campaign, record=None):
    wanted = record.get("round_id", INITIAL_ROUND) if record is not None else identity(campaign)
    for entry in campaign.get("rounds", []):
        if entry["round_id"] == wanted:
            return entry
    if wanted == identity(campaign) and not campaign.get("rounds"):
        return {"round_id": wanted, "protocol": campaign["protocol"],
                "selection_frozen": campaign.get("selection_frozen") is True,
                "confirmation_reserve": campaign["budget"]["confirmation_reserve"]}
    raise ValueError("unknown campaign round")


def ensure_rounds(campaign):
    if not campaign.get("rounds"):
        campaign["rounds"] = [copy.deepcopy(round_for(campaign))]
        campaign["round_id"] = campaign["rounds"][0]["round_id"]
    return campaign["rounds"]


def sync_freeze(campaign, frozen):
    current = round_for(campaign)
    if current["selection_frozen"] and not frozen:
        raise ValueError("cannot reopen exploration after confirmation is frozen")
    campaign["selection_frozen"] = frozen
    if campaign.get("rounds"):
        current["selection_frozen"] = frozen


def development_contract(workspace, state, ledger):
    """Read the criteria accepted for this protocol before submitting trials."""
    campaign = state["research_campaign"]
    protocol_id = campaign["protocol"]["protocol_id"]
    binding = campaign.get("development_contract")
    recorded = ledger.get("development_contracts", {}).get(protocol_id)
    if recorded is not None and binding != recorded:
        raise ValueError("development contract differs from the accepted protocol binding")
    if not isinstance(binding, dict) or set(binding) != {"path", "sha256"}:
        raise ValueError("bounded development requires a bound development contract")
    path = (workspace / binding["path"]).resolve()
    if not path.is_relative_to(workspace):
        raise ValueError("development contract escapes the workspace")
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != binding["sha256"]:
        raise ValueError("development contract fingerprint mismatch")
    contract = json.loads(raw)
    if contract.get("task_id") != state["task_id"] or contract.get("protocol_id") != protocol_id:
        raise ValueError("development contract belongs to another task or protocol")
    specification = contract.get("protocol")
    if not isinstance(specification, dict) or set(specification) != {"path", "sha256"}:
        raise ValueError("development contract requires the accepted protocol reference")
    protocol = (workspace / specification["path"]).resolve()
    if not protocol.is_relative_to(workspace) or hashlib.sha256(protocol.read_bytes()).hexdigest() != specification["sha256"]:
        raise ValueError("accepted development protocol fingerprint mismatch")
    for field in ("development_criteria", "confirmation_criteria"):
        refs = contract.get(field)
        if (not isinstance(refs, list) or not refs or
                any(not isinstance(ref, str) or not ref.strip() for ref in refs) or
                len(set(refs)) != len(refs)):
            raise ValueError(f"{field} must contain unique criterion references")
    if contract.get("accelerator_kind") not in {None, "gpu", "dcu"}:
        raise ValueError("accelerator_kind must be gpu or dcu when specified")
    return contract


def development_trials(ledger):
    current = identity(ledger)
    trials = [trial for trial in ledger["attempts"] if trial["status"] != "released"
              and not (trial["stage"] == "confirmation" and trial.get("round_id", INITIAL_ROUND) == current)]
    if any(trial["status"] in {"reserved", "submitted", "running", "collecting"} for trial in trials):
        raise ValueError("settle pending trials before changing the research phase")
    return [{"trial_id": trial["trial_id"], "attempt": trial["attempt"]} for trial in trials]


def verify_selection_freeze(workspace, state, ledger=None):
    """Verify the committed development decision before confirmation dispatch."""
    campaign = state["research_campaign"]
    if (state.get("intent_profile", {}).get("training_mode") != "bounded_development"
            or campaign.get("selection_frozen") is not True):
        return
    receipt = campaign.get("freeze_receipt")
    if not isinstance(receipt, dict) or set(receipt) != {"path", "sha256"}:
        raise ValueError("bounded development requires a committed freeze receipt")
    path = (workspace / receipt["path"]).resolve()
    if not path.is_relative_to(workspace):
        raise ValueError("freeze receipt escapes the workspace")
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != receipt["sha256"]:
        raise ValueError("freeze receipt fingerprint mismatch")
    decision = json.loads(content)
    gate = campaign["development_gate"]
    expected = {"task_id": state["task_id"], "round_id": identity(campaign),
                "protocol_id": campaign["protocol"]["protocol_id"]}
    if "development_contract" in campaign or (
        ledger is not None and campaign["protocol"]["protocol_id"] in ledger.get("development_contracts", {})
    ):
        if not campaign.get("development_contract"):
            raise ValueError("frozen protocol lost its development contract binding")
        expected["development_contract"] = campaign["development_contract"]
        if ledger is not None:
            development_contract(workspace, state, ledger)
            expected["settled_trials"] = development_trials(ledger)
    for name in ("protocol", "evaluation", "proposal"):
        binding = gate[name]
        artifact = (workspace / binding["path"]).resolve()
        if not artifact.is_relative_to(workspace):
            raise ValueError("freeze evidence escapes the workspace")
        expected[name] = {"path": str(artifact.relative_to(workspace)), "sha256": binding["sha256"]}
    if (any(decision.get(key) != value for key, value in expected.items())
            or decision.get("pre_freeze_action") not in {"freeze_eligible", "freeze_fallback"}):
        raise ValueError("freeze receipt does not bind the current development decision")


def validate_rounds(campaign):
    if not campaign.get("rounds"):
        return
    seen = set()
    for entry in campaign["rounds"]:
        rid = identity(entry)
        if rid in seen or entry.get("parent_round_id") not in seen | {None}:
            raise ValueError("round history requires unique ordered identities")
        if type(entry.get("selection_frozen")) is not bool:
            raise ValueError("round freeze state must be boolean")
        seen.add(rid)
    current = round_for(campaign)
    if current["protocol"] != campaign["protocol"] or current["selection_frozen"] != campaign["selection_frozen"]:
        raise ValueError("active campaign projection differs from immutable round history")


def samples(workspace, reference):
    if not isinstance(reference, dict) or set(reference) != {"path", "sha256"}:
        raise ValueError("sample manifest requires path and sha256")
    if not isinstance(reference["path"], str) or not reference["path"]:
        raise ValueError("sample manifest path must be nonempty text")
    path = (workspace / reference["path"]).resolve()
    if not path.is_relative_to(workspace):
        raise ValueError("sample manifest escapes the workspace")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != reference["sha256"]:
        raise ValueError("sample manifest fingerprint mismatch")
    value = json.loads(data)
    source, ids = value.get("dataset_id"), value.get("sample_ids")
    if not isinstance(source, str) or not source.strip() or not isinstance(ids, list) or not ids:
        raise ValueError("sample manifest requires a stable dataset_id and nonempty sample_ids")
    if any(not isinstance(item, str) or not item.strip() for item in ids) or len(set(ids)) != len(ids):
        raise ValueError("sample_ids must be unique canonical source/group identities")
    return [json.dumps([source, item], ensure_ascii=False) for item in ids]


def conflicts(campaign, current=None):
    current = current or round_for(campaign)
    protected = set(current.get("confirmation_samples", []))
    return [entry["access_id"] for entry in campaign.get("evidence_accesses", [])
            if (entry["round_id"] != current["round_id"] or entry["role"] != "confirmation")
            and protected.intersection(entry["sample_keys"])]


def record_access(workspace, campaign, request):
    rid = request.get("round_id", identity(campaign))
    current = round_for(campaign, {"round_id": rid})
    role, access_id = request["role"], request["access_id"]
    if role not in {"training", "development", "confirmation"}:
        raise ValueError("unknown evidence access role")
    if not isinstance(access_id, str) or not access_id.strip():
        raise ValueError("access_id must be nonempty text")
    if role == "confirmation" and not current["selection_frozen"]:
        return {"action": "blocked", "reason": "selection_not_frozen"}
    entry = {"access_id": access_id, "round_id": rid, "role": role,
             "manifest": copy.deepcopy(request["manifest"]),
             "sample_keys": samples(workspace, request["manifest"])}
    planned = set(current.get("confirmation_samples", []))
    if role == "confirmation" and planned and not set(entry["sample_keys"]) <= planned:
        raise ValueError("confirmation access differs from the frozen sample manifest")
    accesses = campaign.setdefault("evidence_accesses", [])
    previous = next((item for item in accesses if item["access_id"] == access_id), None)
    if previous is not None and previous != entry:
        raise ValueError("access identity was reused for different data")
    if previous is None:
        accesses.append(entry)
    # Preserve even conflicting declarations: an exposure cannot be erased by
    # rejecting a later operation. A caller must not proceed with the data read.
    invalid = {r["round_id"]: conflicts(campaign, r) for r in campaign.get("rounds", [])
               if conflicts(campaign, r)}
    if invalid:
        return {"action": "blocked", "reason": "confirmation_evidence_exposed",
                "recorded_access_id": access_id, "conflicts": invalid}
    return {"action": "recorded", "access_id": access_id, "round_id": rid,
            "sample_count": len(entry["sample_keys"])}


def open_round(workspace, ledger, state, request):
    """Append an approved round; never change an old protocol or refund cost."""
    campaign = state["research_campaign"]
    if ledger["task_id"] != state["task_id"] or ledger["budget"] != campaign["budget"]:
        raise ValueError("parent task or budget changed")
    validate_rounds(ledger)
    spec = {key: value for key, value in request.items() if key != "task_id"}
    rid = spec.get("round_id")
    if not isinstance(rid, str) or not rid.strip():
        raise ValueError("round_id must be nonempty text")
    previous = next((entry for entry in ledger.get("rounds", []) if entry["round_id"] == rid), None)
    if previous is not None:
        if previous.get("opening_spec") != spec:
            raise ValueError("round identity was reused for a different protocol")
        return round_receipt(ledger, previous, "reuse")
    if campaign.get("next_round") != spec:
        raise ValueError("next round must match the professionally planned Task State binding")
    flags = state.get("execution_flags", {})
    if flags.get("execution_allowed") is False or not (flags.get("training_allowed") is True
                                                       or flags.get("execution_allowed") is True):
        return {"action": "plan_only", "reason": "execution_not_authorized"}
    current = round_for(ledger)
    if (campaign["protocol"] != ledger["protocol"] or identity(campaign) != identity(ledger)
            or spec.get("parent_round_id") != current["round_id"]):
        raise ValueError("next round must extend the current parent round")
    sync_freeze(ledger, campaign.get("selection_frozen") is True)
    if not round_for(ledger)["selection_frozen"]:
        return {"action": "blocked", "reason": "parent_round_not_frozen"}
    if any(entry["status"] not in {"completed", "failed", "pruned", "released"}
           or entry.get("actual_cost") is None for entry in ledger["attempts"]):
        return {"action": "blocked", "reason": "await_parent_settlement"}
    if any(type(entry["actual_cost"]) is not int or entry["actual_cost"] < 0 for entry in ledger["attempts"]):
        raise ValueError("settled costs must be nonnegative integers")
    if not any(entry["round_id"] == current["round_id"] and entry["role"] == "confirmation"
               for entry in ledger.get("evidence_accesses", [])):
        return {"action": "blocked", "reason": "parent_confirmation_history_missing"}
    protocol = spec.get("protocol")
    if not isinstance(protocol, dict) or any(not isinstance(protocol.get(key), str) or not protocol[key].strip()
                                             for key in ("protocol_id", "exploration_split", "confirmation_split")):
        raise ValueError("next round requires a complete protocol")
    if protocol["exploration_split"] == protocol["confirmation_split"]:
        raise ValueError("protocol must identify independent splits")
    if any(entry["protocol"]["protocol_id"] == protocol["protocol_id"] for entry in ensure_rounds(ledger)):
        raise ValueError("a new round requires a new protocol identity")
    reserve = spec.get("confirmation_reserve", ledger["budget"]["confirmation_reserve"])
    minimum = spec.get("minimum_trial_cost")
    if minimum is None:
        return {"action": "blocked", "reason": "missing_minimum_trial_cost"}
    if type(reserve) is not int or reserve < 0 or type(minimum) is not int or minimum <= 0:
        raise ValueError("round reserves require an integer reserve and a positive minimum trial cost")
    remaining = ledger["budget"]["cap"] - sum(entry["actual_cost"] for entry in ledger["attempts"])
    if reserve + max(60, minimum) > remaining:
        return {"action": "blocked", "reason": "insufficient_budget", "remaining": max(0, remaining)}
    if not spec.get("confirmation_manifest"):
        return {"action": "blocked", "reason": "independent_evidence_unavailable"}
    keys = samples(workspace, spec["confirmation_manifest"])
    exposed = {key for entry in ledger.get("evidence_accesses", []) for key in entry["sample_keys"]}
    protected = {key for entry in ledger["rounds"] for key in entry.get("confirmation_samples", [])}
    if set(keys) & (exposed | protected):
        return {"action": "blocked", "reason": "confirmation_evidence_already_used"}
    if spec.get("development_manifest") and set(keys) & set(samples(workspace, spec["development_manifest"])):
        return {"action": "blocked", "reason": "confirmation_overlaps_development"}
    entry = {"round_id": rid, "parent_round_id": current["round_id"], "protocol": copy.deepcopy(protocol),
             "selection_frozen": False, "confirmation_reserve": reserve,
             "confirmation_manifest": copy.deepcopy(spec["confirmation_manifest"]),
             "confirmation_samples": keys, "opening_spec": copy.deepcopy(spec)}
    ledger["rounds"].append(entry)
    ledger.update(round_id=rid, protocol=copy.deepcopy(protocol), selection_frozen=False)
    return round_receipt(ledger, entry, "opened")


def round_receipt(ledger, entry, action):
    return {"action": action, "round_id": entry["round_id"],
            "campaign_projection": {"round_id": identity(ledger), "protocol": copy.deepcopy(ledger["protocol"]),
                                    "selection_frozen": ledger["selection_frozen"]},
            "next_action": "persist_campaign_projection_before_dispatch"}

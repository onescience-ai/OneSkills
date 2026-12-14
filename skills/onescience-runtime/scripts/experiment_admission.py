"""Validate trial identities and enforce the approved experiment budget."""

import hashlib
import json
from pathlib import Path
import shutil

from campaign_rounds import (INITIAL_ROUND, RUNTIME_OWNERS, conflicts, development_contract, identity,
                             round_for, validate_rounds, verify_selection_freeze)
from task_paths import read_task_state, task_state_path

ACTIVE = {"reserved", "submitted", "running", "collecting"}
TERMINAL = {"failed", "completed", "pruned", "released"}

def units(value):
    if type(value) is not int or value < 0:
        raise ValueError("budget quantities must be non-negative integers in the declared unit")
    return value


def charged_cost(run):
    actual = run.get("actual_cost")
    if actual is not None and run["status"] in TERMINAL | {"collecting"}:
        return units(actual)
    return units(run["max_cost"])


def admit(state, candidate):
    if state.get("execution_allowed") is False:
        return {"action": "plan_only", "reason": "execution_not_authorized"}
    owner = candidate.get("owner", "onescience-trainer")
    if owner not in RUNTIME_OWNERS:
        raise ValueError("unsupported campaign operation owner")
    if owner == "onescience-trainer" and state.get("training_allowed") is not True:
        return {"action": "plan_only", "reason": "training_not_authorized"}
    if owner != "onescience-trainer" and not (state.get("execution_allowed") is True
                                               or state.get("training_allowed") is True):
        return {"action": "plan_only", "reason": "execution_not_authorized"}
    stage = candidate["stage"]
    if stage not in {"exploration", "confirmation"}:
        raise ValueError("unknown campaign stage")
    budget = state["budget"]
    if not budget["unit"] or candidate["budget_unit"] != budget["unit"]:
        raise ValueError("budget unit mismatch")
    current = round_for(state)
    cap, reserve, estimate = map(units, (budget["cap"], current["confirmation_reserve"], candidate["max_cost"]))
    if reserve > cap or not estimate:
        raise ValueError("invalid budget or zero reservation")
    attempts = state["attempts"]
    by_identity = {(run["trial_id"], run["attempt"]): run for run in attempts}
    if len(by_identity) != len(attempts):
        raise ValueError("duplicate attempt identity")
    trial_id, attempt = candidate["trial_id"], units(candidate["attempt"])
    if not trial_id or attempt < 1:
        raise ValueError("missing trial id or attempt must start at one")
    if any(run["status"] not in ACTIVE | TERMINAL or run["budget_unit"] != budget["unit"]
           or run["stage"] not in {"exploration", "confirmation"} for run in attempts):
        raise ValueError("attempt ledger is inconsistent")
    protocol = current["protocol"]
    requested_round = candidate.get("round_id", INITIAL_ROUND)
    if requested_round != identity(state):
        return {"action": "blocked", "reason": "round_mismatch"}
    fingerprints = (protocol["exploration_split"], protocol["confirmation_split"], protocol["protocol_id"])
    if not all(fingerprints) or fingerprints[0] == fingerprints[1]:
        raise ValueError("protocol must identify independent splits")
    if (candidate["protocol_id"] != protocol["protocol_id"]
            or candidate["split_id"] != protocol[f"{stage}_split"]):
        return {"action": "blocked", "reason": "split_or_protocol_mismatch"}
    same_trial = [run for run in attempts if run["trial_id"] == trial_id]
    if any(any(run.get(field) != candidate.get(field) for field in
               ("stage", "protocol_id", "split_id", "configuration_fingerprint")) for run in same_trial):
        raise ValueError("trial identity was reused for a different experiment")
    if any(run.get("round_id", INITIAL_ROUND) != requested_round
           or run.get("owner", "onescience-trainer") != owner for run in same_trial):
        raise ValueError("trial identity was reused for a different round or owner")
    active = [run for run in same_trial if run["status"] in ACTIVE]
    if len(active) > 1:
        raise ValueError("duplicate in-flight trial")
    if active:
        return {"action": "observe", "trial_id": trial_id, "attempt": active[0]["attempt"]}
    if (trial_id, attempt) in by_identity:
        if by_identity[(trial_id, attempt)]["status"] == "released":
            return {"action": "blocked", "reason": "reservation_released"}
        return {"action": "reuse", "trial_id": trial_id, "attempt": attempt}
    completed = [run for run in same_trial if run["status"] == "completed"]
    if completed:
        return {"action": "reuse", "trial_id": trial_id, "attempt": max(run["attempt"] for run in completed)}
    if attempt != max((run["attempt"] for run in same_trial), default=0) + 1:
        raise ValueError("attempt sequence mismatch")
    if attempt > 1 and (candidate.get("retry_authorized") is not True
                        or by_identity[(trial_id, attempt - 1)]["status"] != "failed"):
        return {"action": "blocked", "reason": "retry_not_authorized"}
    if stage == "exploration" and state.get("selection_frozen") is True:
        return {"action": "blocked", "reason": "exploration_closed"}
    if stage == "confirmation" and state.get("selection_frozen") is not True:
        return {"action": "blocked", "reason": "selection_not_frozen"}
    if conflicts(state):
        return {"action": "blocked", "reason": "confirmation_evidence_exposed"}
    balance = budget_balance(state)
    remaining = balance["exploration_available"] if stage == "exploration" else balance["remaining"]
    if estimate > remaining:
        return {"action": "blocked", "reason": "insufficient_budget", "remaining": max(0, remaining)}
    return {"action": "reserve", "trial_id": trial_id, "attempt": attempt, "max_cost": estimate}


def budget_balance(ledger):
    attempts = ledger["attempts"]
    charged = sum(charged_cost(run) for run in attempts)
    current = round_for(ledger)
    confirmation_cost = sum(charged_cost(run) for run in attempts
                            if run["stage"] == "confirmation"
                            and run.get("round_id", INITIAL_ROUND) == current["round_id"])
    reserve = max(0, current["confirmation_reserve"] - confirmation_cost)
    remaining = max(0, ledger["budget"]["cap"] - charged)
    return {"charged_cost": charged, "remaining": remaining, "confirmation_reserved": reserve,
            "exploration_available": max(0, remaining - reserve)}



def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text")
    return value


BUDGET_FIELDS = ("trial_id", "max_cost", "budget_unit")
TRIAL_FIELDS = ("step_id", "attempt", "stage", "protocol_id", "split_id", "configuration_fingerprint",
                *BUDGET_FIELDS)
OPTIONAL_TRIAL_FIELDS = ("round_id", "owner", "minimum_trial_cost")


def trial_record(candidate):
    return {**{field: candidate[field] for field in TRIAL_FIELDS},
            **{field: candidate[field] for field in OPTIONAL_TRIAL_FIELDS if field in candidate}}


def ledger_path(workspace, task_id):
    key = hashlib.sha256(text(task_id, "task_id").encode()).hexdigest()
    return project_path(workspace, Path(".onescience/experiment-ledger") / f"{key}.json")


def project_path(workspace, path):
    target = (workspace / path).resolve()
    if not target.is_relative_to(workspace):
        raise ValueError("experiment ledger path escapes the workspace")
    return target


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def training_allowed(state):
    return (state.get("execution_flags", {}).get("training_allowed") is True
            and state.get("execution_flags", {}).get("execution_allowed") is not False
            and state.get("training_allowed") is not False
            and state.get("completion_scope") == "scientific_result")


def load_ledger(workspace, state):
    task_id = state["task_id"]
    path = ledger_path(workspace, task_id)
    campaign = state["research_campaign"]
    if not path.exists():
        return {"task_id": task_id, "budget": campaign["budget"], "protocol": campaign["protocol"],
                "selection_frozen": campaign.get("selection_frozen") is True,
                "attempts": campaign.get("attempts", [])}
    return validate_ledger(read(path), state)


def validate_ledger(ledger, state):
    campaign = state["research_campaign"]
    if any(ledger[field] != value for field, value in (
        ("task_id", state["task_id"]), ("protocol", campaign["protocol"]), ("budget", campaign["budget"]),
    )):
        raise ValueError("ledger budget or active protocol changed; use open_round for a planned successor")
    validate_rounds(ledger)
    if identity(ledger) != identity(campaign):
        raise ValueError("persist the active round projection before dispatch")
    return ledger


def trial_step_ids(campaign):
    steps = campaign.get("trial_step_ids")
    if steps is not None and (not isinstance(steps, list) or any(
        not isinstance(step, str) or not step.strip() for step in steps
    )):
        raise ValueError("trial_step_ids must be a list of nonempty step IDs")
    return steps


def receipt(task_id, record):
    return {"task_id": task_id, **trial_record(record)}


def verify_submission(workspace, job):
    binding = job["budget"].get("campaign")
    supplied = job.get("campaign_admission")
    path = task_state_path(workspace, job["task_id"])
    state = read_task_state(path, job["task_id"]) if path.is_file() else {}
    if (state.get("task_id") == job["task_id"]
            and state.get("execution_flags", {}).get("execution_allowed") is False):
        raise ValueError("task execution is not authorized")
    campaign = state.get("research_campaign") if state.get("task_id") == job["task_id"] else None
    path = ledger_path(workspace, job["task_id"])
    ledger = read(path) if path.is_file() else None
    source = ledger if ledger is not None else campaign or {}
    step_attempts = [item for item in source.get("attempts", []) if item["step_id"] == job["step_id"]]
    planned = trial_step_ids(campaign or {}) or []
    if campaign is not None and job["owner"] == "onescience-trainer" and not training_allowed(state):
        raise ValueError("campaign training is not authorized")
    bounded = state.get("intent_profile", {}).get("training_mode") == "bounded_development"
    if state.get("task_id") == job["task_id"] and bounded and job["owner"] == "onescience-trainer":
        if job["step_id"] not in planned:
            raise ValueError("bounded development training requires a planned trial and admission")
    if job["step_id"] not in planned and not step_attempts and binding is None and supplied is None:
        return None
    if campaign is None:
        raise ValueError("campaign training requires a current authorized task and persisted reservation")
    if job["owner"] not in RUNTIME_OWNERS:
        raise ValueError("unsupported campaign operation owner")
    if job["owner"] != "onescience-trainer" and (state.get("execution_flags", {}).get("execution_allowed") is False or not (
            state.get("execution_flags", {}).get("execution_allowed") is True or training_allowed(state))):
        raise ValueError("campaign execution is not authorized")
    if ledger is not None:
        validate_ledger(ledger, state)
        if bounded:
            development_contract(workspace, state, ledger)
    matching = [item for item in step_attempts
                if item["attempt"] == job["attempt"] and item["status"] == "reserved"]
    if ledger is None or len(matching) != 1 or binding is None or supplied is None:
        raise ValueError("campaign training requires a matching persisted reservation and admission receipt")
    record = matching[0]
    if job["owner"] != record.get("owner", "onescience-trainer"):
        raise ValueError("campaign step owner differs from its reservation")
    if (supplied != receipt(job["task_id"], record)
            or binding != {field: record[field] for field in BUDGET_FIELDS}
            or job["configuration_fingerprint"] != record["configuration_fingerprint"]):
        raise ValueError("runtime request does not match the reserved campaign budget and inputs")
    if record.get("round_id", INITIAL_ROUND) != identity(ledger):
        raise ValueError("campaign reservation belongs to a closed round")
    frozen = campaign.get("selection_frozen") is True
    verify_selection_freeze(workspace, state, ledger)
    if (record["stage"] == "confirmation") != frozen or (ledger["selection_frozen"] and not frozen):
        raise ValueError("campaign phase changed before dispatch")
    if bounded and record["stage"] == "confirmation" and not any(
        access["role"] == "confirmation" and access["round_id"] == identity(ledger)
        for access in ledger.get("evidence_accesses", [])
    ):
        raise ValueError("register confirmation sample access before dispatch")
    if conflicts(ledger):
        raise ValueError("confirmation evidence has been exposed outside its frozen role")
    if job["channel"] not in {"local_direct", "local_slurm", "ssh_slurm"}:
        raise ValueError("campaign hard limit requires local direct execution or native Slurm")
    if job["channel"] == "local_direct" and not shutil.which("timeout"):
        raise ValueError("local campaign hard limit requires GNU timeout")
    maximum = units(record["max_cost"])
    if record["budget_unit"] != "wall-seconds" or maximum < 60:
        raise ValueError("unsupported campaign hard limit")
    return maximum


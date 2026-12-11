"""Reserve, settle, and resume attempts in the project experiment ledger."""

import argparse
from contextlib import nullcontext
import json
from pathlib import Path
import re
import sys

from experiment_admission import (BUDGET_FIELDS, admit, budget_balance, charged_cost, ledger_path,
                                  load_ledger, receipt, text, training_allowed, trial_step_ids, trial_record, units)
from campaign_rounds import (development_contract, identity, open_round, record_access,
                             round_for, sync_freeze, verify_selection_freeze)

from job_backend import TERMINAL
from job_lifecycle import Journal, exclusive_file_lock, read, scoped, write


def reserve(workspace, state, candidate, planned_steps=None):
    campaign = state["research_campaign"]
    step_id = text(candidate["step_id"], "step_id")
    fingerprint = candidate["configuration_fingerprint"]
    if not isinstance(fingerprint, str) or not re.fullmatch(r"[0-9a-f]{64}", fingerprint):
        raise ValueError("configuration_fingerprint must be a SHA256")
    text(candidate["trial_id"], "trial_id")
    verdict = admit({**campaign, "training_allowed": training_allowed(state),
                     "execution_allowed": state.get("execution_flags", {}).get("execution_allowed")}, candidate)
    action = verdict["action"]
    if action not in {"reserve", "observe", "reuse"}:
        return verdict
    attempts = campaign["attempts"]
    same_step = {item["trial_id"] for item in attempts if item["step_id"] == step_id}
    same_trial = {item["step_id"] for item in attempts if item["trial_id"] == verdict["trial_id"]}
    if same_step - {verdict["trial_id"]} or same_trial - {step_id}:
        raise ValueError("step and trial must keep their original association")
    journal = Journal(workspace, state["task_id"], step_id, verdict["attempt"])
    if action == "reserve":
        if planned_steps is not None and step_id not in planned_steps:
            return {"action": "blocked", "reason": "step_not_in_campaign_plan"}
        bounded = state.get("intent_profile", {}).get("training_mode") == "bounded_development"
        minimum_costs = campaign.get("trial_minimum_costs", {})
        if not isinstance(minimum_costs, dict):
            raise ValueError("trial_minimum_costs must map step IDs to costs")
        minimum = minimum_costs.get(step_id)
        if bounded and candidate.get("owner", "onescience-trainer") == "onescience-trainer" and minimum is None:
            return {"action": "blocked", "reason": "missing_minimum_trial_cost", "step_id": step_id}
        if minimum is not None:
            if units(minimum) == 0:
                raise ValueError("minimum trial cost must be positive")
            if candidate["max_cost"] < minimum:
                return {"action": "blocked", "reason": "below_minimum_trial_cost", "step_id": step_id,
                        "minimum_trial_cost": minimum, "requested_max_cost": candidate["max_cost"]}
        duplicate = next((item for item in attempts if item["trial_id"] != candidate["trial_id"]
                          and all(item[field] == candidate[field] for field in (
                              "configuration_fingerprint", "stage", "protocol_id", "split_id",
                          ))), None)
        if duplicate:
            return {"action": "blocked", "reason": "duplicate_configuration",
                    "existing_trial_id": duplicate["trial_id"]}
        if journal.path.exists():
            raise ValueError("a runtime record already uses this step and attempt")
        if candidate["budget_unit"] != "wall-seconds" or candidate["max_cost"] < 60:
            return {"action": "blocked", "reason": "unsupported_hard_limit"}
        record = trial_record(candidate)
        record.pop("minimum_trial_cost", None)
        if minimum is not None:
            record["minimum_trial_cost"] = minimum
        record["status"] = "reserved"
        attempts.append(record)
    else:
        record = next(item for item in attempts if item["trial_id"] == verdict["trial_id"]
                      and item["attempt"] == verdict["attempt"])
        if action == "observe" and not journal.path.exists():
            if record["status"] != "reserved":
                raise ValueError("runtime record is missing for an already dispatched trial")
            if (record["stage"] == "confirmation") != campaign["selection_frozen"]:
                return {"action": "blocked", "reason": "phase_changed_before_dispatch"}
            verdict["action"] = "resume_reserved"
    result = {**verdict, "step_id": step_id, "job_record_path": str(journal.path.relative_to(journal.root)),
              "campaign_budget": {field: record[field] for field in BUDGET_FIELDS}}
    if verdict["action"] in {"reserve", "resume_reserved"}:
        result["campaign_admission"] = receipt(state["task_id"], record)
    return result


def settle(journal, campaign, record, release_requested):
    if not journal.path.exists():
        phase_closed = record["stage"] == "exploration" and round_for(campaign, record)["selection_frozen"]
        if record["status"] == "reserved" and (phase_closed or release_requested):
            reason = "exploration_closed" if phase_closed else "retired_before_submission"
            record.update(status="released", actual_cost=0, release_reason=reason)
        if record["status"] == "released":
            return {"action": "released", "status": "released", "actual_cost": 0, "charged_cost": 0}
        return {"action": "await_runtime", "status": record["status"]}
    job = journal.load()
    if job["owner"] != record.get("owner", "onescience-trainer") or job["configuration_fingerprint"] != record["configuration_fingerprint"] or (
        job["budget"].get("campaign") != {field: record[field] for field in BUDGET_FIELDS}
        or job.get("campaign_admission") not in (None, receipt(campaign["task_id"], record))
    ):
        raise ValueError("runtime record does not match the campaign reservation")
    rejected = job["submission_state"] == "rejected"
    actual_cost = 0 if rejected else job.get("campaign_actual_cost")
    state_name = job["execution_state"]
    record["runtime"] = {"record_path": str(journal.path.relative_to(journal.root)), "identity": job["identity"],
                         "execution_state": state_name, "submission_state": job["submission_state"],
                         "exit_code": job["exit_code"], "status_source": job["status_source"],
                         "logs": job["logs"], "artifacts": job["artifacts"]}
    if rejected or state_name in TERMINAL:
        if actual_cost is not None:
            record["actual_cost"] = units(actual_cost)
        if state_name == "succeeded" and job["sync_status"] != "complete":
            record["status"] = "collecting"
            return {"action": "observe", "reason": "await_artifact_collection", "status": record["status"],
                    "actual_cost": record.get("actual_cost"), "charged_cost": charged_cost(record)}
        record["status"] = "completed" if state_name == "succeeded" else "failed"
        if record["status"] == "failed":
            record["failure"] = {"reason": job.get("rejection_evidence") if rejected else state_name,
                                 "result_identity": "not_a_result"}
        return {"action": "settled", "status": record["status"], "actual_cost": record.get("actual_cost"),
                "charged_cost": charged_cost(record)}
    record["status"] = "running" if state_name == "running" else "submitted"
    return {"action": "observe", "status": record["status"]}


def snapshot(workspace, state, request):
    ledger = state["research_campaign"]
    attempts = [{**item, "job_record_path": str(Journal(workspace, state["task_id"], item["step_id"],
                                                         item["attempt"]).path.relative_to(workspace))}
                for item in ledger["attempts"]]
    return {"action": "snapshot", **ledger, "attempts": attempts, **budget_balance(ledger)}


def update(workspace, action, request):
    root = workspace.resolve(strict=True)
    state_path = scoped(root, ".onescience/task_state.json")
    lock = scoped(root, ".onescience/experiment-ledger.lock")
    with exclusive_file_lock(lock):
        state = read(state_path)
        if request.get("task_id", state["task_id"]) != state["task_id"]:
            raise ValueError("request task differs from the current Task State")
        verify_selection_freeze(root, state)
        if action == "open_round":
            path = ledger_path(root, state["task_id"])
            ledger = read(path) if path.exists() else load_ledger(root, state)
            result = open_round(root, ledger, state, request)
            path.parent.mkdir(parents=True, exist_ok=True)
            write(path, ledger)
            return result
        ledger = load_ledger(root, state)
        verify_selection_freeze(root, state, ledger)
        frozen = state["research_campaign"].get("selection_frozen") is True
        sync_freeze(ledger, frozen)
        ledger_state = {**state, "research_campaign": ledger}
        path = ledger_path(root, state["task_id"])
        job_lock = nullcontext()
        if action == "settle":
            record, = [item for item in ledger["attempts"]
                       if item["trial_id"] == request["trial_id"] and item["attempt"] == request["attempt"]]
            journal = Journal(root, state["task_id"], record["step_id"], record["attempt"])
            job_lock = journal.lock(create=True)
        with job_lock:
            if action == "settle":
                result = settle(journal, ledger, record, request.get("release_if_unsubmitted") is True)
            elif action == "reserve":
                if state.get("intent_profile", {}).get("training_mode") == "bounded_development":
                    development_contract(root, state, ledger)
                    protocol_id = ledger["protocol"]["protocol_id"]
                    ledger.setdefault("development_contracts", {})[protocol_id] = state["research_campaign"]["development_contract"]
                # The accepted plan can add or revise pending steps without rewriting the ledger.
                ledger_state["research_campaign"] = {**ledger, "trial_minimum_costs":
                                                      state["research_campaign"].get("trial_minimum_costs", {})}
                result = reserve(root, ledger_state, request, trial_step_ids(state["research_campaign"]))
            elif action == "record_access":
                result = record_access(root, ledger, request)
            else:
                result = snapshot(root, ledger_state, request)
            path.parent.mkdir(parents=True, exist_ok=True)
            write(path, ledger)
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("reserve", "settle", "snapshot", "open_round", "record_access"))
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--input", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        if args.action != "snapshot" and args.input is None:
            parser.error("--input is required for reserve and settle")
        output = scoped(args.workspace.resolve(strict=True), args.output) if args.output else None
        if output is not None and output.exists():
            raise ValueError("ledger action receipt already exists; use a new output path")
        result = json.dumps(update(args.workspace, args.action, read(args.input) if args.input else {}),
                            ensure_ascii=False)
        if output is not None:
            with output.open("x", encoding="utf-8") as stream:
                stream.write(result + "\n")
        print(result)
    except (KeyError, OSError, TypeError, ValueError) as error:
        parser.exit(2, f"invalid campaign state update: {error}\n")


if __name__ == "__main__":
    main()

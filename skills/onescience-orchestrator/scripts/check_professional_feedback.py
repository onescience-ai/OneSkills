#!/usr/bin/env python3
"""Check one bound professional assessment and its pre-freeze handoff."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile


CHECK_STATES = {"met", "violated", "unknown", "not_applicable"}


def summarize(required_refs, evaluation=None):
    required = set(required_refs)
    if not required or "" in required or len(required) != len(required_refs):
        raise ValueError("required criterion references must be nonempty and unique")

    states = {}
    if evaluation is not None:
        if not isinstance(evaluation, dict) or not isinstance(evaluation.get("checks"), list):
            raise ValueError("the evaluation must contain a checks list")
        for check in evaluation["checks"]:
            if not isinstance(check, dict) or not isinstance(check.get("criterion_ref"), str):
                raise ValueError("each check must have a string criterion_ref")
            ref = check["criterion_ref"]
            if ref not in required:
                continue
            if ref in states:
                raise ValueError(f"duplicate check for {ref}")
            state = check.get("state")
            if not isinstance(state, str) or state not in CHECK_STATES:
                raise ValueError(f"invalid state for {ref}")
            states[ref] = state

    pending = [
        {"criterion_ref": ref, "state": states.get(ref, "missing")}
        for ref in required_refs
        if states.get(ref) != "met"
    ]
    return {"all_required_met": not pending, "pending": pending}


def read_bound_json(path, digest, label):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != digest:
        raise ValueError(f"{label} SHA-256 does not match the accepted artifact")
    value = json.loads(content)
    if not isinstance(value, dict):
        raise ValueError(f"the {label} must be a JSON object")
    return value


def pre_freeze_action(
    coverage, evaluation, evaluation_sha256, proposal=None, *,
    require_review=False, comparisons=None, diagnostic_sha256=None,
):
    if evaluation is None:
        return "await_development_evaluation"
    spec = evaluation.get("spec_refs")
    if not isinstance(spec, dict) or spec.get("data_role") != "development":
        raise ValueError("pre-freeze review requires an evaluation with development data role")
    for role, expected in (comparisons or {}).items():
        binding = spec.get(role)
        if not isinstance(binding, dict) or binding.get("sha256") != expected:
            raise ValueError(f"development evaluation does not bind the expected {role}")
    if proposal is None:
        if coverage["all_required_met"] and not require_review:
            return "freeze_eligible"
        return "expert_review_required"

    proposal = proposal.get("planner_proposal", proposal)
    if not isinstance(proposal, dict) or proposal.get("planner_id") != "onescience-experiment-optimization":
        raise ValueError("pre-freeze review requires the experiment optimization proposal")
    details = proposal.get("planning_details")
    direction = details.get("direction_decision") if isinstance(details, dict) else None
    review = direction.get("pre_freeze") if isinstance(direction, dict) else None
    if not isinstance(review, dict) or review.get("evaluation_sha256") != evaluation_sha256:
        raise ValueError("pre-freeze proposal does not bind the current development evaluation")
    if review.get("diagnostic_sha256") != diagnostic_sha256:
        raise ValueError("pre-freeze proposal does not bind the supplied development diagnosis")

    reason = review.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValueError("pre-freeze proposal must explain its decision")
    action = review.get("action")
    decision = direction.get("decision")
    if action == "approve_candidate" and decision == "promote":
        if not coverage["all_required_met"]:
            raise ValueError("candidate approval requires all declared development checks to be met")
        if require_review and diagnostic_sha256 is None:
            raise ValueError("candidate approval requires a bound development diagnosis")
        return "freeze_eligible"
    if action == "continue_development" and decision in ("propose_routes", "deepen", "add_control", "pivot"):
        steps = proposal.get("plan_fragment")
        if not isinstance(steps, list) or not steps:
            raise ValueError("continuing development requires a next action in the proposal")
        return action
    if action == "freeze_fallback" and decision == "stop":
        if require_review and diagnostic_sha256 is None:
            raise ValueError("fallback freeze requires a bound development diagnosis")
        return action
    if action == "stop_development" and decision == "stop":
        return action
    raise ValueError("pre-freeze action and expert direction are inconsistent")


def checked_ref(workspace, reference):
    path = (workspace / reference["path"]).resolve()
    if not path.is_relative_to(workspace):
        raise ValueError("frozen artifact escapes the workspace")
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(block)
    digest = hasher.hexdigest()
    if digest != reference["sha256"]:
        raise ValueError(f"artifact fingerprint mismatch: {path.name}")
    return {"path": str(path.relative_to(workspace)), "sha256": digest}


def campaign_state(workspace, task_id=None):
    runtime = Path(__file__).resolve().parents[2] / "onescience-runtime/scripts"
    if str(runtime) not in sys.path:
        sys.path.insert(0, str(runtime))
    from experiment_admission import load_ledger
    from task_paths import read_task_state, task_state_path

    workspace = workspace.resolve()
    state = read_task_state(task_state_path(workspace, task_id), task_id)
    campaign = state["research_campaign"]
    flags = state.get("execution_flags", {})
    authorized = (flags.get("execution_allowed") is not False
                  and (flags.get("execution_allowed") is True or flags.get("training_allowed") is True))
    if state["intent_profile"]["training_mode"] != "bounded_development" or not authorized:
        raise ValueError("decision requires an authorized bounded development workflow")
    return state, load_ledger(workspace, state)


def settled_trials(ledger):
    from experiment_admission import ACTIVE

    if any(trial["status"] in ACTIVE for trial in ledger["attempts"]):
        raise ValueError("settle pending trials before changing the research phase")
    return [{"trial_id": trial["trial_id"], "attempt": trial["attempt"]}
            for trial in ledger["attempts"] if trial["status"] != "released"]


def check_stop(workspace, direction, coverage, ledger, assessment):
    from experiment_admission import budget_balance

    stop = direction.get("stop") or {}
    if stop.get("scope") not in {"factor", "round", "objective"}:
        raise ValueError("stop requires an explicit scope")
    if stop.get("assessment_sha256") != assessment["sha256"]:
        raise ValueError("stop must bind the current assessment")
    if set(stop.get("pending_criteria", [])) != {item["criterion_ref"] for item in coverage["pending"]}:
        raise ValueError("stop must account for the outstanding criteria")
    kind = stop.get("reason_kind")
    if kind == "budget":
        minimum = stop.get("minimum_next_cost")
        if type(minimum) is not int or minimum <= 0 or stop.get("budget_unit") != ledger["budget"]["unit"]:
            raise ValueError("budget stop requires the minimum effective next cost in ledger units")
        available = budget_balance(ledger)["exploration_available"]
        if available >= minimum:
            raise ValueError("available budget supports the minimum effective next action")
    elif kind not in {"no_effective_action", "constraint"}:
        raise ValueError("stop requires a budget, feasibility or constraint basis")
    rationale = stop.get("reason")
    evidence = stop.get("evidence")
    if not isinstance(rationale, str) or not rationale.strip() or not isinstance(evidence, list) or not evidence:
        raise ValueError("stop requires a reason and evidence references")
    for reference in evidence:
        checked_ref(workspace, reference)
    if kind == "no_effective_action":
        examined = stop.get("examined_routes")
        if (not isinstance(examined, list) or not examined or
                any(not isinstance(route, str) or not route.strip() for route in examined)):
            raise ValueError("feasibility stop requires the routes examined and their disposition")
    return stop


def review_development(workspace, state, ledger, diagnostic):
    from campaign_rounds import development_contract, development_trials
    from experiment_admission import budget_balance

    campaign = state["research_campaign"]
    gate = campaign["development_gate"]
    contract = development_contract(workspace, state, ledger)
    criteria = contract["development_criteria"]
    if "required_criteria" in gate and gate["required_criteria"] != criteria:
        raise ValueError("review criteria differ from the accepted development contract")
    trials = development_trials(ledger)
    protocol = checked_ref(workspace, gate["protocol"])
    if protocol != checked_ref(workspace, contract["protocol"]):
        raise ValueError("review protocol differs from the accepted development contract")
    evaluation_ref = checked_ref(workspace, gate["evaluation"])
    evaluation = read_bound_json(workspace / evaluation_ref["path"], evaluation_ref["sha256"], "evaluation")
    spec = evaluation["spec_refs"]
    if checked_ref(workspace, spec["protocol"]) != protocol:
        raise ValueError("development evaluation does not bind the current protocol")
    model, reference = (checked_ref(workspace, spec[role]) for role in ("model", "reference"))
    diagnostic_hash = None
    if diagnostic is not None:
        diagnostic = checked_ref(workspace, diagnostic)
        diagnostic_hash = diagnostic["sha256"]
        diagnosis = read_bound_json(workspace / diagnostic["path"], diagnostic_hash, "diagnostic")
        if diagnosis.get("evaluation", {}).get("sha256") != evaluation_ref["sha256"]:
            raise ValueError("development diagnosis does not bind the current development evaluation")
    coverage = summarize(criteria, evaluation)
    facts = {**coverage, "budget": {"unit": ledger["budget"]["unit"], **budget_balance(ledger)},
             "settled_trials": trials}
    proposal_ref, proposal = None, None
    if gate.get("proposal"):
        proposal_ref = checked_ref(workspace, gate["proposal"])
        proposal = read_bound_json(workspace / proposal_ref["path"], proposal_ref["sha256"], "proposal")
    action = pre_freeze_action(
        coverage, evaluation, evaluation_ref["sha256"], proposal,
        require_review=proposal is None or gate.get("pre_freeze_review_required") is True,
        diagnostic_sha256=diagnostic_hash,
    )
    facts["pre_freeze_action"] = action
    if proposal is None:
        return facts
    direction = proposal.get("planner_proposal", proposal)["planning_details"]["direction_decision"]
    review = direction["pre_freeze"]
    if review.get("settled_trials") != trials:
        raise ValueError("development decision does not cover the current settled trials")
    if action in {"freeze_fallback", "stop_development"}:
        stop = check_stop(workspace, direction, coverage, ledger, evaluation_ref)
        if action == "freeze_fallback" and stop["scope"] == "factor":
            raise ValueError("stopping one factor does not close development")
    if action == "continue_development":
        facts["plan_fragment"] = proposal.get("planner_proposal", proposal)["plan_fragment"]
    if action not in {"freeze_eligible", "freeze_fallback"}:
        return facts
    selected = checked_ref(workspace, direction["selected_model"])
    if action == "freeze_eligible" and selected != model:
        raise ValueError("promoted model differs from the evaluated candidate")
    return {**facts, "task_id": state["task_id"], "round_id": campaign.get("round_id", "initial"),
               "protocol_id": campaign["protocol"]["protocol_id"], "protocol": protocol,
               "evaluation": evaluation_ref, "proposal": proposal_ref,
               "diagnostic": diagnostic, "selected": selected, "reference": reference,
               "development_contract": campaign["development_contract"]}


def commit_freeze(workspace, output, *, diagnostic=None, task_id=None):
    """Commit the current accepted development decision as an immutable receipt."""
    workspace = workspace.resolve()
    state, ledger = campaign_state(workspace, task_id)
    from task_paths import task_state_path
    campaign = state["research_campaign"]
    path = (workspace / output).resolve()
    if not path.is_relative_to(workspace) or path == task_state_path(workspace, task_id):
        raise ValueError("invalid freeze receipt path")
    if campaign.get("selection_frozen") is True:
        from campaign_rounds import verify_selection_freeze

        existing = campaign.get("freeze_receipt")
        if not existing or (workspace / existing["path"]).resolve() != path:
            raise ValueError("cannot replace a registered freeze receipt")
        verify_selection_freeze(workspace, state, ledger)
        return {**read_bound_json(path, existing["sha256"], "freeze receipt"), "freeze_receipt": existing}
    payload = review_development(workspace, state, ledger, diagnostic)
    if payload["pre_freeze_action"] not in {"freeze_eligible", "freeze_fallback"}:
        return payload
    content = (json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    receipt = {"path": str(path.relative_to(workspace)), "sha256": hashlib.sha256(content).hexdigest()}
    with tempfile.NamedTemporaryFile(dir=path.parent) as stream:
        stream.write(content)
        stream.flush()
        os.fsync(stream.fileno())
        try:
            os.link(stream.name, path)
        except FileExistsError:
            if path.read_bytes() != content:
                raise ValueError("freeze receipt already exists with different content")
    return {**payload, "freeze_receipt": receipt}


def close_campaign(workspace, *, diagnostic=None, task_id=None):
    """Apply the scientific outcome to Task State after the agreed delivery steps."""
    workspace = workspace.resolve()
    campaign_state(workspace, task_id)
    from task_paths import task_state_path
    from campaign_rounds import development_contract, verify_selection_freeze
    from job_lifecycle import exclusive_file_lock, write

    state_path = task_state_path(workspace, task_id)
    with exclusive_file_lock(state_path.with_name("experiment-ledger.lock")):
        state, ledger = campaign_state(workspace, task_id)
        campaign = state["research_campaign"]
        if state.get("active_step", {}).get("status") in {"pending", "running"}:
            raise ValueError("complete the active delivery step before closing the task")
        if any(step.get("status") in {"pending", "active"} for step in state.get("global_plan", [])):
            raise ValueError("resolve the outstanding planned steps before closing the task")
        settled_trials(ledger)
        contract = development_contract(workspace, state, ledger)
        if campaign.get("selection_frozen") is not True:
            outcome = review_development(workspace, state, ledger, diagnostic)
            if outcome["pre_freeze_action"] != "stop_development":
                return {"action": "continue", **outcome}
            proposal = checked_ref(workspace, campaign["development_gate"]["proposal"])
        else:
            verify_selection_freeze(workspace, state, ledger)
            if not campaign.get("confirmation_evaluation"):
                return {"action": "await_confirmation_evaluation"}
            freeze = checked_ref(workspace, campaign["freeze_receipt"])
            frozen = read_bound_json(workspace / freeze["path"], freeze["sha256"], "freeze receipt")
            assessment = checked_ref(workspace, campaign["confirmation_evaluation"])
            evaluation = read_bound_json(workspace / assessment["path"], assessment["sha256"], "confirmation assessment")
            spec = evaluation["spec_refs"]
            expected = {"model": frozen["selected"], "reference": frozen["reference"], "protocol": frozen["protocol"]}
            if spec.get("data_role") != "confirmation" or any(
                checked_ref(workspace, spec[role]) != reference for role, reference in expected.items()
            ):
                raise ValueError("confirmation assessment must bind the frozen model, reference and protocol")
            outcome = summarize(contract["confirmation_criteria"], evaluation)
            if outcome["all_required_met"]:
                state.update(status="complete", current_phase="complete")
                write(state_path, state)
                return {"action": "closed", "status": "complete", **outcome}
            if not campaign.get("stop_proposal"):
                return {"action": "review_followup", **outcome}
            proposal = checked_ref(workspace, campaign["stop_proposal"])
        document = read_bound_json(workspace / proposal["path"], proposal["sha256"], "stop proposal")
        proposal = document.get("planner_proposal", document)
        direction = proposal["planning_details"]["direction_decision"]
        if proposal.get("planner_id") != "onescience-experiment-optimization" or direction.get("decision") != "stop":
            raise ValueError("closing outstanding objectives requires an accepted professional stop proposal")
        if campaign.get("selection_frozen") is True:
            stop = check_stop(workspace, direction, outcome, ledger, assessment)
        else:
            stop = direction["stop"]
        if stop["scope"] != "objective":
            return {"action": "review_followup", **outcome}
        state.update(status="partial", current_phase="partial")
        write(state_path, state)
        return {"action": "closed", "status": "partial", **outcome}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--criterion-ref", action="append", required=True)
    parser.add_argument("--evaluation", type=Path)
    parser.add_argument("--sha256")
    parser.add_argument("--pre-freeze", action="store_true")
    parser.add_argument("--require-development-review", action="store_true")
    parser.add_argument("--candidate-sha256")
    parser.add_argument("--reference-sha256")
    parser.add_argument("--development-diagnostic", type=Path)
    parser.add_argument("--diagnostic-sha256")
    parser.add_argument("--development-proposal", type=Path)
    parser.add_argument("--proposal-sha256")
    args = parser.parse_args()
    if bool(args.evaluation) != bool(args.sha256):
        parser.error("--evaluation and --sha256 must be supplied together")
    if bool(args.development_proposal) != bool(args.proposal_sha256):
        parser.error("--development-proposal and --proposal-sha256 must be supplied together")
    if args.development_proposal and not (args.pre_freeze and args.evaluation):
        parser.error("--development-proposal requires --pre-freeze and --evaluation")
    if bool(args.development_diagnostic) != bool(args.diagnostic_sha256):
        parser.error("--development-diagnostic and --diagnostic-sha256 must be supplied together")
    if args.development_diagnostic and not (args.pre_freeze and args.evaluation):
        parser.error("--development-diagnostic requires --pre-freeze and --evaluation")
    if bool(args.candidate_sha256) != bool(args.reference_sha256):
        parser.error("--candidate-sha256 and --reference-sha256 must be supplied together")
    if (args.require_development_review or args.candidate_sha256) and not args.pre_freeze:
        parser.error("development review and comparison bindings require --pre-freeze")
    if args.require_development_review and not args.candidate_sha256:
        parser.error("--require-development-review requires candidate and reference SHA-256 bindings")
    try:
        evaluation = read_bound_json(args.evaluation, args.sha256, "evaluation") if args.evaluation else None
        result = summarize(args.criterion_ref, evaluation)
        if args.pre_freeze:
            if args.development_diagnostic:
                diagnostic = read_bound_json(
                    args.development_diagnostic, args.diagnostic_sha256, "diagnostic"
                )
                binding = diagnostic.get("evaluation")
                if not isinstance(binding, dict) or binding.get("sha256") != args.sha256:
                    raise ValueError("development diagnosis does not bind the current development evaluation")
            proposal = (read_bound_json(args.development_proposal, args.proposal_sha256, "proposal")
                        if args.development_proposal else None)
            comparisons = (
                {"model": args.candidate_sha256, "reference": args.reference_sha256}
                if args.candidate_sha256 else None
            )
            result["pre_freeze_action"] = pre_freeze_action(
                result, evaluation, args.sha256, proposal,
                require_review=args.require_development_review, comparisons=comparisons,
                diagnostic_sha256=args.diagnostic_sha256,
            )
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))


def campaign_main(action, argv):
    parser = argparse.ArgumentParser(description="Review or commit an accepted campaign decision.")
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--task-id")
    if action == "commit-freeze":
        parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--development-diagnostic")
    parser.add_argument("--diagnostic-sha256")
    args = parser.parse_args(argv)
    if bool(args.development_diagnostic) != bool(args.diagnostic_sha256):
        parser.error("diagnostic path and SHA-256 must be supplied together")
    diagnostic = ({"path": args.development_diagnostic, "sha256": args.diagnostic_sha256}
                  if args.development_diagnostic else None)
    try:
        if action == "commit-freeze":
            result = commit_freeze(args.workspace, args.output, diagnostic=diagnostic, task_id=args.task_id)
        elif action == "close-campaign":
            result = close_campaign(args.workspace, diagnostic=diagnostic, task_id=args.task_id)
        else:
            state, ledger = campaign_state(args.workspace, args.task_id)
            result = review_development(args.workspace.resolve(), state, ledger, diagnostic)
    except (KeyError, OSError, TypeError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(result, ensure_ascii=False))
    if action == "commit-freeze" and "freeze_receipt" not in result:
        parser.exit(1)


if __name__ == "__main__":
    if sys.argv[1:2] and sys.argv[1] in {"review-development", "commit-freeze", "close-campaign"}:
        campaign_main(sys.argv[1], sys.argv[2:])
    else:
        main()

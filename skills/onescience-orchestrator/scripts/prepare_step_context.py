#!/usr/bin/env python3
"""Build a step-scoped handoff without copying the full task history.

Reads JSON or YAML and verifies the execution site for steps that need one.
This prepares model input, but does not edit a host's conversation history.
"""

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "onescience-runtime/scripts"))
from task_paths import site_workspace, task_state_path


HISTORY_FIELDS = {
    "messages", "conversation_history", "execution_transcript", "task_state",
    "global_plan", "events", "observations", "active_skill_context",
}
SNAPSHOT_FIELDS = (
    "metadata_source", "script_path", "skills_roots", "snapshot_path",
    "snapshot_sha256", "source_fingerprint", "inventory_complete", "exit_code",
)


def remove_legacy_filesystem_fields(step):
    for source in (step, step["task_context"], step.get("inputs")):
        if isinstance(source, dict):
            for field in ("task_filesystem", "remote_task_filesystem", "task_filesystem_required"):
                source.pop(field, None)


def mapping(value, name):
    if not isinstance(value, dict):
        raise ValueError(f"{name} must be a mapping")
    return value


def sequence(value, name):
    if not isinstance(value, list):
        raise ValueError(f"{name} must be a list")
    return value


def unique(values):
    result, seen = [], set()
    for value in values:
        key = json.dumps(value, ensure_ascii=False, sort_keys=True, allow_nan=False)
        if key not in seen:
            seen.add(key)
            result.append(copy.deepcopy(value))
    return result


def select(items, requested, key, name, include_global=False):
    requested = sequence(requested, name + " selector")
    if any(not isinstance(item, str) or not item for item in requested):
        raise ValueError(f"{name} selectors must be nonempty strings")
    index = {}
    for item in sequence(items, name):
        mapping(item, name + " entry")
        identity = item.get(key)
        if not isinstance(identity, str) or not identity or identity in index:
            raise ValueError(f"{name} entries require unique {key}")
        index[identity] = item
    missing = set(requested) - index.keys()
    if missing:
        raise ValueError(f"Unknown {name}: {sorted(missing)}")
    selected = set(requested)
    return [copy.deepcopy(item) for identity, item in index.items()
            if identity in selected or (include_global and item.get("scope") == "global")]


def merge_requirements(inherited, local):
    merged = {}
    for item in inherited + sequence(local, "requirements"):
        mapping(item, "requirement")
        identity = item.get("id")
        if not isinstance(identity, str) or not identity:
            raise ValueError("Each requirement needs an id")
        if identity in merged and merged[identity] != item:
            raise ValueError(f"Conflicting requirement {identity}; update its source first")
        merged[identity] = copy.deepcopy(item)
    return list(merged.values())


def bind_current_context(state, selection, context):
    """Project already identified intent and observations; never decide science."""
    if "intent_aspect_keys" in selection:
        profile = mapping(state.get("intent_profile"), "current intent_profile")
        aspects = select(profile.get("intent_aspects", []), selection["intent_aspect_keys"],
                         "aspect_key", "intent aspects")
        if not aspects:
            raise ValueError("select at least one current intent aspect")
        value = {key: copy.deepcopy(profile[key])
                 for key in ("domain_hints", "operation_types", "training_mode") if key in profile}
        value["intent_aspects"] = aspects
        bind_current_value(context, "current_intent", value)
    for selector in ("latest_observation", "campaign_round"):
        if selector not in selection:
            continue
        if type(selection[selector]) is not bool:
            raise ValueError(f"{selector} selector must be boolean")
        if not selection[selector]:
            continue
        if selector == "latest_observation":
            observations = sequence(state.get("observations", []), "observations")
            if not observations:
                raise ValueError("no current observation is available")
            value = copy.deepcopy(mapping(observations[-1], "latest observation"))
            bind_current_value(context, selector, value)
        else:
            campaign = mapping(state.get("research_campaign"), "research_campaign")
            value = {"round_id": campaign.get("round_id", "initial"),
                     "protocol": copy.deepcopy(campaign["protocol"]),
                     "selection_frozen": campaign.get("selection_frozen") is True}
            if value["selection_frozen"] and "freeze_receipt" in campaign:
                value["freeze_receipt"] = copy.deepcopy(campaign["freeze_receipt"])
            bind_current_value(context, "current_round", value)


def bind_current_value(context, key, value):
    if key in context and context[key] != value:
        raise ValueError(f"stale {key}; rebuild the handoff from current Task State")
    context[key] = value


def bind_claim_validation(state, step, detail_id):
    delivery_scopes = {"spec_delivery", "code_delivery"}
    if state.get("completion_scope") in delivery_scopes or step.get("completion_scope") in delivery_scopes:
        raise ValueError("claim validation cannot dispatch in a delivery-only task or step")
    if step["execution_skill"] not in {"onescience-experiment-analyzer", "onescience-experiment-evaluation"}:
        raise ValueError("claim validation requires an Experiment Analyzer or Experiment Evaluation owner")
    active = mapping(state.get("active_step"), "active claim validation step")
    if (active.get("detail_bundle_id") != detail_id
            or active.get("status") not in {"pending", "running"}
            or any(active.get(field) != step[field] for field in ("step_id", "attempt", "execution_skill"))):
        raise ValueError("claim validation handoff does not match the active step and attempt")
    detail, = select(state.get("plan_detail_store", []), [detail_id],
                     "detail_bundle_id", "plan details")
    stages = state.get("global_plan", [])
    stage, = select(stages, [active.get("claim_validation_stage_id")], "stage_id", "plan stages")
    if (detail.get("stage_id") != stage["stage_id"] or stage.get("detail_bundle_id") != detail_id
            or stage.get("status") not in {"pending", "active"}
            or any(entry.get("execution_skill") != step["execution_skill"] for entry in (stage, detail))):
        raise ValueError("claim validation handoff does not match a dispatchable plan stage")
    dependencies = select(stages, stage.get("depends_on", []), "stage_id", "plan stages")
    if any(dependency.get("status") != "done" for dependency in dependencies):
        raise ValueError("claim validation plan stage has unfinished dependencies")
    bundle = mapping(detail.get("detail_bundle"), "claim validation detail bundle")
    if bundle.get("bundle_kind") != "validation_spec":
        raise ValueError("claim validation requires a validation_spec bundle")
    specification = mapping(bundle.get("payload"), "claim validation specification")
    if not specification:
        raise ValueError("claim validation specification must not be empty")
    inputs = mapping(step.setdefault("inputs", {}), "inputs")
    if "validation_spec" in inputs and inputs["validation_spec"] != specification:
        raise ValueError("handoff validation_spec conflicts with the current claim validation stage")
    inputs["validation_spec"] = copy.deepcopy(specification)
    step["execution_flags"]["training_allowed"] = False


def bind_artifact_layout(state, step):
    """Project placement rules without changing step inputs or artifact references."""
    active = state.get("active_step") or {}
    metadata = ".onescience"
    if state.get("output_root"):
        workspace = Path(state["output_root"]).resolve()
        state_path = task_state_path(workspace, step["task_id"])
        task_dir = site_workspace(workspace, state_path)
        metadata = state_path.parent.relative_to(workspace).as_posix()
        for key, path in (("task_dir", task_dir), ("task_state_path", state_path)):
            for source in (state, step, step["task_context"]):
                if key in source and source[key] != str(path):
                    raise ValueError(f"{key} belongs to a different task")
            if task_dir != workspace or key in state:
                step[key] = str(path)
    scope = metadata
    if active.get("step_id") == step["step_id"] and "round_index" in active:
        number = active["round_index"]
        if type(number) is not int or number < 1:
            raise ValueError("round_index must be a positive integer")
        scope = f"{metadata}/round_{number}"

    paths = {
        "models": "models", "scripts": "scripts", "configs": "configs",
        "raw_data": "data/raw", "processed_data": "data/processed",
        "pretrained_weights": "weights/pretrained", "trained_weights": "weights/trained",
        "predictions": "outputs/predictions", "figures": "outputs/figures",
        "reports": "outputs/reports", "evaluation_outputs": "outputs/evaluation",
        "logs": "logs", "paper2code_work": f"{metadata}/paper2code_work",
    }
    overrides = mapping(state.get("task_layout", {}), "task_layout")
    unknown = overrides.keys() - paths.keys()
    if unknown:
        raise ValueError(f"Unknown task layout roles: {sorted(unknown)}")
    for role, path in overrides.items():
        if not isinstance(path, str) or not path.strip():
            raise ValueError(f"task layout path for {role} must be a nonempty string")
    paths.update(overrides)
    paths.update({name: f"{scope}/{name}" for name in (
        "handoff", "planning", "training", "inference", "runtime", "evaluation", "analysis",
    )})
    paths.update({name: f"{metadata}/{name}" for name in (
        "environment", "resources", "knowledge",
    )})
    if metadata != ".onescience":
        paths["environment"] = f"{metadata}/.onescience/environment"
        paths["runtime"] = scope.replace(metadata, ".onescience", 1) + "/runtime"
    if "artifact_layout" in step and step["artifact_layout"] != paths:
        raise ValueError("handoff artifact_layout conflicts with the prepared task layout")
    step["artifact_layout"] = paths


def bind_execution_site(state, step):
    """Require the Runtime owner and the saved site binding for a new execution."""
    active = state.get("active_step") or {}
    inputs = mapping(step.get("inputs", {}), "inputs")
    job_control = mapping(inputs.get("job_control") or {}, "job_control")
    action = job_control.get("action")
    submit = action in {"submit_and_wait", "submit_only"}
    runtime = step["execution_skill"] == "onescience-runtime"
    if runtime and action in {"observe", "wait", "cancel", "record"}:
        return
    if runtime and action is None and inputs.get("ledger_action") in {
        "reserve", "settle", "snapshot", "open_round", "record_access"
    }:
        return
    site_required = (active.get("step_id") == step["step_id"]
                     and active.get("execution_site_required") is True)
    # Runtime defaults to submit_and_wait even when job_control is omitted.
    delivery = step.get("completion_scope", state.get("completion_scope")) in {"code_delivery", "spec_delivery"}
    default_run = runtime and not delivery and step.get("execution_flags", {}).get("execution_allowed") is not False
    if not (submit or site_required or default_run):
        return
    if not runtime:
        raise ValueError("Business execution must be dispatched to onescience-runtime")

    binding = mapping(state.get("execution_site"), "verified execution_site")
    root = state.get("output_root")
    if not isinstance(root, str) or not root:
        raise ValueError("execution_site requires the task output_root")
    workspace = Path(root).resolve()
    task_dir = site_workspace(workspace, task_state_path(workspace, step["task_id"]))
    config = task_dir / ".onescience" / "onescience.json"
    if binding.get("config_path") != str(config):
        raise ValueError(f"execution_site must bind {config}")
    verifier = Path(__file__).resolve().parents[2] / "onescience-installer" / "scripts" / "task_environment.py"
    completed = subprocess.run(
        [sys.executable, "-B", str(verifier), "verify", "--task-dir", str(task_dir)],
        capture_output=True, text=True, check=False,
    )
    if completed.returncode:
        raise ValueError(f"Execution site verification failed for {config}: {completed.stderr.strip()}")
    verified = json.loads(completed.stdout)
    if binding != verified["binding"]:
        raise ValueError("Task State execution_site does not match the current site and environment receipts")
    for key, value in {
        "config_path": str(config), "target_identity": binding["target_identity"],
        "execution_target": verified["execution_target"], "site_facts": verified["site_facts"],
    }.items():
        if key in inputs and inputs[key] != value:
            raise ValueError(f"handoff {key} conflicts with the verified execution_site")
        inputs[key] = value
    step["inputs"] = inputs


def prepare(state, handoff):
    mapping(state, "task state")
    mapping(handoff, "handoff")
    step = copy.deepcopy(mapping(handoff.get("step_handoff", handoff), "step_handoff"))
    for field in ("step_id", "execution_skill", "step_goal"):
        if not isinstance(step.get(field), str) or not step[field].strip():
            raise ValueError(f"{field} must be a nonempty string")
    attempt = step.setdefault("attempt", 1)
    if type(attempt) is not int or attempt < 1:
        raise ValueError("attempt must be a positive integer")
    task_id = state.get("task_id") or step.get("task_id")
    if not isinstance(task_id, str) or not task_id:
        raise ValueError("task_id is required in task state or handoff")
    if step.get("task_id", task_id) != task_id:
        raise ValueError("handoff belongs to a different task")
    step["task_id"] = task_id
    context = mapping(step.setdefault("task_context", {}), "task_context")
    for value in (step, context):
        forbidden = HISTORY_FIELDS.intersection(value)
        if forbidden:
            raise ValueError(f"Move history out of handoff: {sorted(forbidden)}")
    # Unknown step-specific fields and all of inputs are preserved verbatim.
    goal = state.get("user_goal") or context.get("user_goal")
    if not isinstance(goal, str) or not goal.strip():
        raise ValueError("user_goal is required; a step title cannot replace it")
    context["user_goal"] = goal
    context["constraints"] = unique(
        sequence(state.get("constraints", []), "task constraints")
        + sequence(context.get("constraints", []), "step constraints")
    )
    inherited_flags = mapping(state.get("execution_flags", {}), "task execution_flags")
    local_flags = mapping(step.get("execution_flags", {}), "step execution_flags")
    for flags in (inherited_flags, local_flags):
        for name in ("training_allowed", "execution_allowed", "autonomous_mode"):
            if name in flags and type(flags[name]) is not bool:
                raise ValueError(f"{name} must be a boolean")
    flags = {**inherited_flags, **local_flags}
    if (inherited_flags.get("autonomous_mode") is False
            and local_flags.get("autonomous_mode") is True):
        raise ValueError("handoff cannot override the task's autonomous_mode restriction")
    if inherited_flags.get("execution_allowed") is False:
        if local_flags.get("execution_allowed") is True:
            raise ValueError("handoff cannot override the task's execution prohibition")
        flags["execution_allowed"] = False
    if "training_allowed" in state and type(state["training_allowed"]) is not bool:
        raise ValueError("task training_allowed must be a boolean")
    if "training_allowed" in state and "training_allowed" not in inherited_flags:
        flags.setdefault("training_allowed", state["training_allowed"])
    training_values = [inherited_flags.get("training_allowed"), state.get("training_allowed")]
    if any(value is False for value in training_values):
        if local_flags.get("training_allowed") is True:
            raise ValueError("handoff cannot override the task's training prohibition")
        flags["training_allowed"] = False
    step["execution_flags"] = flags
    if "output_root" in state:
        for target in (step, context):
            if "output_root" in target and target["output_root"] != state["output_root"]:
                raise ValueError("Conflicting output_root; replan explicitly before dispatch")
        step["output_root"] = copy.deepcopy(state["output_root"])
    bind_artifact_layout(state, step)
    bind_execution_site(state, step)
    remove_legacy_filesystem_fields(step)
    if state.get("scnet_env") and step["execution_skill"] in {"onescience-runtime", "onescience-runsite", "scnet-chat"}:
        inputs = mapping(step.setdefault("inputs", {}), "inputs")
        reference = state["scnet_env"]
        if not isinstance(reference, str) or not Path(reference).is_absolute():
            raise ValueError("scnet_env must be an absolute credential file reference")
        if inputs.get("scnet_env", reference) != reference:
            raise ValueError("scnet_env conflicts with the current task")
        inputs["scnet_env"] = reference
    # A spec-delivery step can be part of a larger code-delivery task.
    if "completion_scope" in state:
        step.setdefault("completion_scope", state["completion_scope"])
        permitted = {"spec_delivery": {"spec_delivery"},
                     "code_delivery": {"spec_delivery", "code_delivery"}}
        if (state["completion_scope"] in permitted
                and step["completion_scope"] not in permitted[state["completion_scope"]]):
            raise ValueError("handoff cannot expand the task's completion_scope")

    selection = mapping(step.pop("context_selection", {}), "context_selection")
    unknown = set(selection) - {"requirement_ids", "artifact_ids", "resource_result_ids",
                                "claim_validation_detail_id", "intent_aspect_keys",
                                "latest_observation", "campaign_round"}
    if unknown:
        raise ValueError(f"Unknown context selectors: {sorted(unknown)}")
    bind_current_context(state, selection, context)
    active = state.get("active_step")
    if "claim_validation_detail_id" in selection:
        bind_claim_validation(state, step, selection["claim_validation_detail_id"])
        if not selection.get("artifact_ids") or context.get("relevant_artifacts"):
            raise ValueError("claim validation requires selecting artifacts by artifact_ids, not inline")
    elif isinstance(active, dict) and "claim_validation_stage_id" in active:
        raise ValueError("active claim validation step requires claim_validation_detail_id")
    requirements = select(state.get("requirement_ledger", []),
                          selection.get("requirement_ids", []), "id", "requirements", True)
    ledger = state.get("requirement_ledger", [])
    if (any(item.get("scope") != "global" for item in ledger)
            and "requirement_ids" not in selection and not step.get("requirements")):
        raise ValueError("Select requirement_ids explicitly; do not drop the task ledger")
    step["requirements"] = merge_requirements(requirements, step.get("requirements", []))
    artifacts = select(state.get("artifacts", []), selection.get("artifact_ids", []),
                       "artifact_id", "artifacts")
    context["relevant_artifacts"] = unique(
        sequence(context.get("relevant_artifacts", []), "relevant_artifacts") + artifacts
    )
    if "resource_result_ids" in selection:
        results = select(state.get("resource_results", []), selection["resource_result_ids"],
                         "resource_result_id", "resource results")
        for result in results:
            if result.get("task_id", task_id) != task_id:
                raise ValueError("resource result belongs to a different task")
        step["resource_retrieval_results"] = unique(
            sequence(step.get("resource_retrieval_results", []), "resource_retrieval_results")
            + results
        )
    for result in sequence(step.get("resource_retrieval_results", []), "resource_retrieval_results"):
        mapping(result, "resource result")
        if result.get("task_id", task_id) != task_id:
            raise ValueError("resource result belongs to a different task")
    discovery = mapping(state.get("skill_metadata_discovery", {}), "skill_metadata_discovery")
    if discovery and "metadata_snapshot" not in context:
        context["metadata_snapshot"] = {
            key: copy.deepcopy(discovery[key]) for key in SNAPSHOT_FIELDS if key in discovery
        }
    step["context_policy"] = {
        "call_id": f"{task_id}/{step['step_id']}/{attempt}",
        "history_scope": "current_call_only",
        "release_after": "result_persisted_and_accepted",
        "host_release_verified": False,
    }
    return {"step_handoff": step}


def read_document(path):
    import yaml
    from discover_skill_metadata import yaml_loader

    _, loader = yaml_loader()
    try:
        return mapping(yaml.load(path.read_text(encoding="utf-8"), Loader=loader), str(path))
    except yaml.YAMLError as exc:
        raise ValueError(f"Invalid document {path}: {exc}") from exc


def atomic_write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         prefix=path.name + ".", suffix=".tmp", delete=False) as stream:
            temporary = stream.name
            stream.write(text)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-state", type=Path, required=True)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.output.resolve() in {args.task_state.resolve(), args.handoff.resolve()}:
            raise ValueError("output must not overwrite the task state or original handoff")
        result = prepare(read_document(args.task_state), read_document(args.handoff))
        content = json.dumps(result, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
        atomic_write(args.output, content)
    except (OSError, ValueError, TypeError, ImportError) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps({"context_path": str(args.output),
                      "sha256": hashlib.sha256(content.encode()).hexdigest(),
                      "bytes": len(content.encode()), "host_release_verified": False}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Resolve a persisted runtime attempt for a new orchestrator invocation."""
import argparse
import json
from pathlib import Path
import sys

runtime_scripts = Path(__file__).resolve().parents[2] / "onescience-runtime" / "scripts"
sys.path.insert(0, str(runtime_scripts))
from job_lifecycle import Journal, read
from task_paths import read_task_state, task_state_path
from job_backend import TERMINAL


def resume(workspace, event=None, task_id=None):
    root = workspace.resolve(strict=True)
    task_id = task_id or (event or {}).get("task_id")
    state_path = task_state_path(root, task_id)
    if event and not state_path.is_file():
        return {"action": "ignore", "reason": "different_attempt"}
    state = read_task_state(state_path, task_id)
    step = state.get("active_step") or {}
    if state.get("status") in {"complete", "complete_with_caveats"} or step.get("status") in {
        "done", "failed", "demo_pass", "unverified"
    }:
        return {"action": "ignore", "reason": "step_already_closed"}
    if not state.get("task_id") or not step.get("step_id"):
        return {"action": "ignore", "reason": "no_active_step"}
    journal = Journal(root, state["task_id"], step["step_id"], step.get("attempt", 1))
    if event is not None and any(event.get(key) != value for key, value in journal.key.items()):
        return {"action": "ignore", "reason": "different_attempt"}
    if not journal.path.is_file():
        return {"action": "ignore", "reason": "no_runtime_record"}
    job = journal.load()
    result = journal.view(job)
    observation = result["execution_result"]["observation"]
    reference = observation.get("in_flight_job") or {
        **journal.key, "owner": job["owner"], "job_record_path": observation["job_record_path"],
        "resume_manifest_path": job["resume_manifest_path"],
    }
    active_reference = step.get("in_flight_job")
    if active_reference and any(active_reference.get(key) != reference.get(key) for key in (
        "task_id", "step_id", "attempt", "owner", "job_record_path", "resume_manifest_path"
    )):
        raise ValueError("active in-flight reference differs from the runtime record")
    expected_owner = step.get("execution_skill")
    if expected_owner and expected_owner != reference["owner"]:
        raise ValueError("runtime owner differs from the active step")
    if event is not None and (event.get("job_record_path") != reference["job_record_path"]
                              or not job["identity"] or event.get("identity") != job["identity"]):
        return {"action": "ignore", "reason": "different_job"}
    if job["submission_state"] == "prepared":
        return {"action": "ignore", "reason": "submission_not_started"}
    settled = job["execution_state"] in TERMINAL or job["submission_state"] == "rejected"
    ready = settled and "in_flight_job" not in observation
    return {
        "action": "resume_owner" if ready else "observe",
        "reference": reference, "runtime_observation": observation["runtime"],
        "execution_result": result["execution_result"],
        "execution_flags": state.get("execution_flags", {}),
        "constraints": state.get("constraints", []),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--task-id")
    parser.add_argument("--event", type=Path, help="optional host wake hint JSON")
    args = parser.parse_args()
    try:
        print(json.dumps(resume(args.workspace, read(args.event) if args.event else None, args.task_id), ensure_ascii=False))
        return 0
    except (KeyError, TypeError, ValueError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

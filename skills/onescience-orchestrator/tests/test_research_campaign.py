import fcntl
import hashlib
import importlib.util
import json
import math
import random
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch


SKILLS = Path(__file__).resolve().parents[2]


def load(relative):
    path = SKILLS / relative
    spec = importlib.util.spec_from_file_location(path.stem, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = load("onescience-report-generator/scripts/finalize_report.py")
compiler = load("onescience-report-generator/scripts/compile_evidence.py")
scorer = load("onescience-experiment-evaluation/scripts/score_predictions.py")
trainer_trial = load("onescience-trainer/scripts/trial_result.py")
short_trials = load("onescience-experiment-analyzer/scripts/compare_short_trials.py")
feedback = load("onescience-orchestrator/scripts/check_professional_feedback.py")
sys.path.insert(0, str(SKILLS / "onescience-runtime/scripts"))
budget_state = load("onescience-runtime/scripts/experiment_ledger.py")
admit = budget_state.admit
from job_lifecycle import Journal
import job_backend


class CampaignTest(unittest.TestCase):
    def bind_development_contract(self, root, state, specification=None):
        name = "development-contract.json"
        path = root / name
        if specification is None:
            protocol = root / "protocol.json"
            protocol.write_text(json.dumps(state["research_campaign"]["protocol"]), encoding="utf-8")
            specification = {"path": protocol.name, "sha256": hashlib.sha256(protocol.read_bytes()).hexdigest()}
        contract = {"task_id": state["task_id"], "protocol_id": state["research_campaign"]["protocol"]["protocol_id"],
                    "protocol": specification,
                    "development_criteria": ["target"], "confirmation_criteria": ["target"]}
        path.write_text(json.dumps(contract), encoding="utf-8")
        state["research_campaign"]["development_contract"] = {
            "path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def setUp(self):
        self.state = {"training_allowed": True, "selection_frozen": False,
                      "budget": {"unit": "cpu-seconds", "cap": 100, "confirmation_reserve": 40},
                      "protocol": {"protocol_id": "protocol", "exploration_split": "dev", "confirmation_split": "test"},
                      "attempts": []}
        self.candidate = {"trial_id": "train", "attempt": 1, "stage": "exploration", "max_cost": 30,
                          "budget_unit": "cpu-seconds", "protocol_id": "protocol", "split_id": "dev"}

    def test_no_train_and_reservation(self):
        self.assertEqual(admit(self.state, self.candidate)["action"], "reserve")
        self.state["training_allowed"] = False
        self.assertEqual(admit(self.state, self.candidate)["action"], "plan_only")

    def test_recovery_observes_and_counts_inflight(self):
        self.state["attempts"] = [{**self.candidate, "status": "reserved", "max_cost": 40}]
        self.assertEqual(admit(self.state, {**self.candidate, "attempt": 2})["action"], "observe")
        self.assertEqual(admit(self.state, {**self.candidate, "trial_id": "other"})["reason"],
                         "insufficient_budget")

    def test_confirmation_frozen_and_not_used_for_exploration(self):
        confirmation = {**self.candidate, "stage": "confirmation", "split_id": "test", "max_cost": 80}
        self.assertEqual(admit(self.state, confirmation)["reason"], "selection_not_frozen")
        self.assertEqual(admit(self.state, {**self.candidate, "split_id": "test"})["reason"],
                         "split_or_protocol_mismatch")
        self.state["selection_frozen"] = True
        self.assertEqual(admit(self.state, confirmation)["action"], "reserve")
        self.assertEqual(admit(self.state, self.candidate)["reason"], "exploration_closed")

    def test_retry_requires_permission_and_cost(self):
        self.state["attempts"] = [{**self.candidate, "status": "failed", "actual_cost": 35}]
        retry = {**self.candidate, "attempt": 2}
        self.assertEqual(admit(self.state, retry)["reason"], "retry_not_authorized")
        self.assertEqual(admit(self.state, {**retry, "retry_authorized": True})["reason"],
                         "insufficient_budget")

    def trial_workspace(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name)
        (root / ".onescience").mkdir()
        (root / "run.json").write_text("{}", encoding="utf-8")
        state_file = root / ".onescience/task_state.json"
        campaign = {**self.state, "budget": {"unit": "wall-seconds", "cap": 180, "confirmation_reserve": 60},
                    "trial_step_ids": ["train", "confirm"]}
        task = {"task_id": "experiment", "completion_scope": "scientific_result",
                "execution_flags": {"training_allowed": True}, "research_campaign": campaign}
        state_file.write_text(json.dumps(task), encoding="utf-8")
        candidate = {**self.candidate, "budget_unit": "wall-seconds", "max_cost": 120,
                     "step_id": "train", "configuration_fingerprint": "a" * 64}
        spec = {"channel": "local_slurm", "owner": "onescience-trainer", "local_work_dir": ".",
                "target": {"script": "train.sh"}, "resume_manifest_path": "run.json",
                "preflight_passed": True, "execution_readiness": "ready", "preflight_status": "passed",
                "configuration_fingerprint": candidate["configuration_fingerprint"]}
        return root, state_file, task, candidate, spec

    def test_campaign_requires_receipts_only_for_bound_steps(self):
        root, state_file, task, candidate, spec = self.trial_workspace()
        trial = Journal(root, "experiment", "train", 1)
        with patch.object(job_backend, "prepare", return_value="true\n") as prepare, \
                patch.object(job_backend, "submit", return_value={"pid": 123}) as dispatch, \
                patch.object(job_backend, "observe", return_value={"execution_state": "running", "source": "test"}):
            with self.assertRaisesRegex(ValueError, "persisted reservation"):
                trial.submit(spec)
            prepare.assert_not_called()
            self.assertEqual(budget_state.update(root, "reserve", {**candidate, "step_id": "fit"})["reason"],
                             "step_not_in_campaign_plan")
            self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "reserve")
            ordinary = Journal(root, "experiment", "fit", 1)
            ordinary_spec = {**spec, "channel": "local_direct"}
            task["execution_flags"]["training_allowed"] = False
            state_file.write_text(json.dumps(task), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "not authorized"):
                ordinary.submit(ordinary_spec)
            task["execution_flags"]["training_allowed"] = True
            state_file.write_text(json.dumps(task), encoding="utf-8")
            job, _ = ordinary.submit(ordinary_spec)
            self.assertNotIn("campaign_limit_minutes", job)
            dispatch.assert_called_once()
            del task["research_campaign"]["trial_step_ids"]
            state_file.write_text(json.dumps(task), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "admission receipt"):
                trial.submit(spec)

    def test_closed_phase_releases_unsubmitted_reservation(self):
        root, state_file, task, candidate, _ = self.trial_workspace()
        self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "reserve")
        self.assertEqual(budget_state.update(root, "settle", candidate)["action"], "await_runtime")
        task["research_campaign"]["selection_frozen"] = True
        state_file.write_text(json.dumps(task), encoding="utf-8")
        confirmation = {**candidate, "trial_id": "confirm", "step_id": "confirm", "stage": "confirmation",
                        "split_id": "test", "configuration_fingerprint": "b" * 64}
        self.assertEqual(budget_state.update(root, "reserve", confirmation)["reason"], "insufficient_budget")
        self.assertEqual(budget_state.update(root, "settle", candidate)["action"], "released")
        snapshot = budget_state.update(root, "snapshot", {})
        self.assertEqual(snapshot["charged_cost"], 0)
        self.assertEqual(snapshot["attempts"][0]["release_reason"], "exploration_closed")
        self.assertNotIn("failure", snapshot["attempts"][0])
        self.assertEqual(budget_state.update(root, "reserve", confirmation)["action"], "reserve")

    def test_bounded_development_rechecks_before_confirmation(self):
        root, state_file, state, candidate, spec = self.trial_workspace()
        state["intent_profile"] = {"training_mode": "bounded_development"}
        campaign = state["research_campaign"]
        campaign["trial_minimum_costs"] = {"train": 60, "confirm": 60, "next-fit": 60}

        def bind(name, content):
            path = root / name
            path.write_text(json.dumps(content), encoding="utf-8")
            return {"path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

        protocol = bind("protocol.json", {"id": "protocol", "criterion": "target"})
        self.bind_development_contract(root, state, protocol)
        reference = bind("reference.json", {"coefficients": [0]})
        model = bind("model.json", {"coefficients": [1]})
        samples = bind("confirmation.json", {"dataset_id": "dataset", "sample_ids": ["held-out"]})
        access = {"access_id": "confirm", "role": "confirmation", "manifest": samples}
        gate = campaign["development_gate"] = {"protocol": protocol, "required_criteria": ["target"]}
        frozen_path = Path(".onescience/freeze-initial.json")

        def development(step, outcome, decision, action, fragment=()):
            gate["evaluation"] = bind(f"assessment-{step}.json", {
                "spec_refs": {"model": model, "reference": reference, "protocol": protocol,
                              "data_role": "development"},
                "checks": [{"criterion_ref": "target", "state": outcome},
                           {"criterion_ref": "proxy", "state": "met"}],
            })
            direction = {
                "decision": decision, "selected_model": model,
                "pre_freeze": {"action": action, "reason": "Bound development evidence",
                               "evaluation_sha256": gate["evaluation"]["sha256"], "settled_trials": []},
            }
            if decision == "stop":
                direction["stop"] = {"scope": "objective", "reason_kind": "no_effective_action",
                                     "assessment_sha256": gate["evaluation"]["sha256"],
                                     "pending_criteria": ["target"], "reason": "No remaining observable difference",
                                     "examined_routes": ["The available correction changes only the proxy"],
                                     "evidence": [gate["evaluation"]]}
            gate["proposal"] = bind(f"proposal-{step}.json", {
                "planner_id": "onescience-experiment-optimization",
                "planning_details": {"direction_decision": direction},
                "plan_fragment": list(fragment),
            })
            state_file.write_text(json.dumps(state), encoding="utf-8")

        development(1, "violated", "deepen", "continue_development", [{"action": "adjust_fit"}])
        proposal = gate.pop("proposal")
        state_file.write_text(json.dumps(state), encoding="utf-8")
        self.assertEqual(feedback.commit_freeze(root, frozen_path)["pre_freeze_action"], "expert_review_required")
        self.assertFalse((root / frozen_path).exists())
        gate["proposal"] = proposal
        state_file.write_text(json.dumps(state), encoding="utf-8")
        self.assertEqual(feedback.commit_freeze(root, frozen_path)["pre_freeze_action"],
                         "continue_development")
        self.assertFalse((root / frozen_path).exists())
        self.assertEqual(budget_state.update(root, "record_access", access)["reason"], "selection_not_frozen")
        # Recovery resumes the original reservation and preserves the confirmation reserve.
        self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "reserve")
        self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "resume_reserved")
        next_trial = {
            **candidate, "trial_id": "next", "step_id": "confirm",
            "configuration_fingerprint": "b" * 64, "max_cost": 90,
        }
        self.assertEqual(budget_state.update(root, "reserve", next_trial)["reason"], "insufficient_budget")
        self.assertEqual(budget_state.update(root, "settle", {
            **candidate, "release_if_unsubmitted": True,
        })["action"], "released")
        campaign["trial_step_ids"].append("next-fit")
        state_file.write_text(json.dumps(state), encoding="utf-8")
        next_trial["step_id"] = "next-fit"
        self.assertEqual(budget_state.update(root, "reserve", next_trial)["action"], "reserve")
        self.assertEqual(budget_state.update(root, "settle", {
            **next_trial, "release_if_unsubmitted": True,
        })["action"], "released")
        development(2, "violated", "promote", "approve_candidate")
        gate["required_criteria"] = ["proxy"]
        state_file.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "accepted development contract"):
            feedback.commit_freeze(root, frozen_path)
        gate["required_criteria"] = ["target"]
        state_file.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "requires all declared development checks"):
            feedback.commit_freeze(root, frozen_path)
        development(2, "violated", "deepen", "continue_development", [{"action": "diagnose_failure"}])
        self.assertEqual(feedback.close_campaign(root)["action"], "continue")
        self.assertEqual(feedback.close_campaign(root)["plan_fragment"], [{"action": "diagnose_failure"}])
        development(2, "violated", "stop", "stop_development")
        decision = feedback.commit_freeze(root, frozen_path)
        self.assertEqual(decision["pre_freeze_action"], "stop_development")
        self.assertEqual(decision["pending"], [{"criterion_ref": "target", "state": "violated"}])
        self.assertFalse((root / frozen_path).exists())
        development(3, "met", "promote", "approve_candidate")
        first = feedback.commit_freeze(root, frozen_path)
        self.assertEqual(feedback.commit_freeze(root, frozen_path), first)
        self.assertEqual(first["pre_freeze_action"], "freeze_eligible")

        campaign["selection_frozen"] = True
        state_file.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "committed freeze"):
            budget_state.update(root, "record_access", access)
        campaign["freeze_receipt"] = first["freeze_receipt"]
        state_file.write_text(json.dumps(state), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "replace a registered freeze"):
            feedback.commit_freeze(root, Path("other-freeze.json"))
        confirmation = {**candidate, "trial_id": "confirm", "step_id": "confirm",
                        "stage": "confirmation", "split_id": "test", "max_cost": 60,
                        "configuration_fingerprint": "b" * 64}
        reservation = budget_state.update(root, "reserve", confirmation)
        self.assertEqual(reservation["action"], "reserve")
        with self.assertRaisesRegex(ValueError, "register confirmation sample access"):
            Journal(root, "experiment", "confirm", 1).submit({
                **spec, "configuration_fingerprint": confirmation["configuration_fingerprint"],
                "campaign_admission": reservation["campaign_admission"],
                "budget": {"campaign": reservation["campaign_budget"]},
            })
        self.assertEqual(budget_state.update(root, "record_access", access)["action"], "recorded")
        development(4, "met", "promote", "approve_candidate")
        with self.assertRaisesRegex(ValueError, "current development decision"):
            budget_state.update(root, "record_access", access)

    def test_two_completed_trials_with_an_open_objective_dispatch_followup(self):
        root, state_file, state, candidate, _ = self.trial_workspace()
        state["status"] = "in_progress"
        state["intent_profile"] = {"training_mode": "bounded_development"}
        campaign = state["research_campaign"]
        campaign["budget"] = {"unit": "wall-seconds", "cap": 600, "confirmation_reserve": 120}
        campaign["trial_step_ids"] = ["first", "second", "next"]
        campaign["trial_minimum_costs"] = {"next": 60}
        state["global_plan"] = [{"stage_id": "report", "status": "done"}]

        def bind(name, content):
            path = root / name
            path.write_text(json.dumps(content), encoding="utf-8")
            return {"path": name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

        protocol = bind("protocol.json", {"criterion": "target"})
        self.bind_development_contract(root, state, protocol)
        model = bind("model.json", {"coefficients": [1]})
        baseline = bind("baseline.json", {"coefficients": [0]})
        first_model = bind("model-first.json", {"coefficients": [2]})
        first_evaluation = bind("development-first.json", {
            "spec_refs": {"data_role": "development", "model": first_model,
                          "reference": baseline, "protocol": protocol},
            "checks": [{"criterion_ref": "target", "state": "violated"}],
        })
        evaluation = bind("development.json", {
            "spec_refs": {"data_role": "development", "model": model, "reference": baseline, "protocol": protocol},
            "checks": [{"criterion_ref": "target", "state": "violated"},
                       {"criterion_ref": "proxy", "state": "met"}],
        })
        diagnostic = bind("comparison.json", {
            "evaluation": evaluation,
            "diagnostics": [{"diagnostic_id": "change", "source_artifact_ids": ["first", "second"],
                             "condition": "Comparable assessments of the first and second trials"}],
        })
        state["artifacts"] = [{"artifact_id": "first", **first_evaluation},
                              {"artifact_id": "second", **evaluation},
                              {"artifact_id": "comparison", **diagnostic}]
        trials = [{"trial_id": name, "attempt": 1} for name in ("first", "second")]
        ledger = budget_state.load_ledger(root, state)
        ledger["development_contracts"] = {"protocol": campaign["development_contract"]}
        ledger["attempts"] = [
            {**candidate, **trial, "step_id": trial["trial_id"], "status": "completed", "actual_cost": 60}
            for trial in trials
        ]
        ledger_path = budget_state.ledger_path(root, state["task_id"])
        ledger_path.parent.mkdir()
        ledger_path.write_text(json.dumps(ledger))
        review = {"action": "stop_development", "evaluation_sha256": evaluation["sha256"],
                  "settled_trials": trials, "reason": "Budget review"}
        direction = {"decision": "stop", "pre_freeze": review, "stop": {
            "scope": "objective", "reason_kind": "budget", "assessment_sha256": evaluation["sha256"],
            "pending_criteria": ["target"], "reason": "Budget review", "evidence": [evaluation],
            "minimum_next_cost": 60, "budget_unit": "wall-seconds",
        }}
        proposal = {"planner_id": "onescience-experiment-optimization",
                    "planning_details": {"direction_decision": direction}}
        gate = campaign["development_gate"] = {"protocol": protocol, "evaluation": evaluation}
        state_file.write_text(json.dumps(state))
        pending = feedback.close_campaign(root)
        self.assertEqual(pending["pre_freeze_action"], "expert_review_required")
        self.assertEqual(pending["pending"], [{"criterion_ref": "target", "state": "violated"}])
        self.assertEqual(pending["settled_trials"], trials)
        confirmation = bind("confirmation.json", {
            "spec_refs": {"data_role": "confirmation", "model": model,
                          "reference": baseline, "protocol": protocol},
            "checks": [{"criterion_ref": "target", "state": "met"}],
        })
        gate["evaluation"] = confirmation
        state_file.write_text(json.dumps(state))
        with self.assertRaisesRegex(ValueError, "development data role"):
            feedback.close_campaign(root)

        gate["evaluation"] = evaluation
        gate["proposal"] = bind("stop.json", proposal)
        state_file.write_text(json.dumps(state))
        with self.assertRaisesRegex(ValueError, "available budget supports"):
            feedback.close_campaign(root)
        review.update(action="continue_development", reason="Test an observable failure mode")
        review["diagnostic_sha256"] = diagnostic["sha256"]
        direction["decision"] = "deepen"
        proposal["plan_fragment"] = [{"stage_id": "next", "operation_type": "execute_experiment_trial"}]
        gate["proposal"] = bind("continue.json", proposal)
        state_file.write_text(json.dumps(state))
        outcome = feedback.close_campaign(root, diagnostic=diagnostic)
        self.assertEqual(outcome["pre_freeze_action"], "continue_development")
        self.assertEqual(outcome["budget"]["exploration_available"], 360)
        self.assertEqual(outcome["plan_fragment"], proposal["plan_fragment"])
        next_trial = {**candidate, "trial_id": "next", "step_id": "next", "max_cost": 120,
                      "configuration_fingerprint": "c" * 64}
        self.assertEqual(budget_state.update(root, "reserve", next_trial)["action"], "reserve")
        self.assertEqual(json.loads(state_file.read_text())["status"], state["status"])

    def test_local_bounded_trial_runs_and_settles_with_measured_cost(self):
        root, state_file, task, candidate, spec = self.trial_workspace()
        task["intent_profile"] = {"training_mode": "bounded_development"}
        self.bind_development_contract(root, task)
        task["research_campaign"]["trial_minimum_costs"] = {"train": 60}
        state_file.write_text(json.dumps(task), encoding="utf-8")
        (root / "train.sh").write_text("exit 0\n", encoding="utf-8")
        local = {**spec, "channel": "local_direct"}
        with self.assertRaisesRegex(ValueError, "planned trial"):
            Journal(root, "experiment", "unplanned", 1).submit(local)
        reservation = budget_state.update(root, "reserve", candidate)
        journal = Journal(root, "experiment", "train", 1)
        job, _ = journal.submit({**local, "campaign_admission": reservation["campaign_admission"],
                                 "budget": {"campaign": reservation["campaign_budget"]}})
        deadline = time.monotonic() + 8
        while job["execution_state"] != "succeeded" and time.monotonic() < deadline:
            time.sleep(0.05)
            job, _ = journal.observe()
        self.assertEqual(job["execution_state"], "succeeded")
        self.assertEqual(job["campaign_limit_seconds"], 120)
        result = budget_state.update(root, "settle", candidate)
        self.assertEqual(result["status"], "completed")
        self.assertGreater(result["actual_cost"], 0)
        self.assertLess(result["actual_cost"], 120)

    def test_local_campaign_deadline_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            script = root / "long.sh"
            script.write_text("sleep 20 &\nwait\n", encoding="utf-8")
            subprocess.run([sys.executable, "-c", job_backend.PROCESS, "run",
                            str(root), str(script), "1"],
                           start_new_session=True, timeout=5, check=True)
            result = json.loads((root / "exit.json").read_text())
            self.assertEqual(result["execution_state"], "timed_out")
            self.assertGreaterEqual(result["campaign_actual_cost"], 1)

    def test_retired_step_releases_under_submission_lock_and_invalidates_receipt(self):
        root, _, _, candidate, spec = self.trial_workspace()
        reservation = budget_state.update(root, "reserve", candidate)
        journal = Journal(root, "experiment", "train", 1)
        original_write = budget_state.write

        def write_with_lock(path, ledger):
            with (journal.path.parent.parent / "step.lock").open() as stream:
                with self.assertRaises(BlockingIOError):
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            original_write(path, ledger)

        request = {**candidate, "release_if_unsubmitted": True}
        with patch.object(budget_state, "write", side_effect=write_with_lock):
            self.assertEqual(budget_state.update(root, "settle", request)["action"], "released")
        self.assertEqual(budget_state.update(root, "settle", request)["actual_cost"], 0)
        self.assertEqual(budget_state.update(root, "reserve", candidate)["reason"], "reservation_released")
        with patch.object(job_backend, "submit") as dispatch:
            with self.assertRaisesRegex(ValueError, "persisted reservation"):
                journal.submit({**spec, "campaign_admission": reservation["campaign_admission"],
                                "budget": {"campaign": reservation["campaign_budget"]}})
            dispatch.assert_not_called()

    def test_reserved_runtime_handoff_reconciles_without_duplicate_submission(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".onescience").mkdir()
            (root / "run.json").write_text("{}", encoding="utf-8")
            state_file = root / ".onescience/task_state.json"
            self.state["budget"] = {"unit": "wall-seconds", "cap": 240, "confirmation_reserve": 60}
            task = {"task_id": "experiment", "completion_scope": "scientific_result",
                    "execution_flags": {"training_allowed": False}, "research_campaign": self.state}
            candidate = {**self.candidate, "budget_unit": "wall-seconds", "max_cost": 125,
                         "step_id": "train", "configuration_fingerprint": "a" * 64}
            state_file.write_text(json.dumps(task), encoding="utf-8")
            self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "plan_only")
            task["execution_flags"]["training_allowed"] = True
            state_file.write_text(json.dumps(task), encoding="utf-8")
            self.assertEqual(budget_state.update(root, "reserve", {**candidate, "max_cost": 181})["reason"],
                             "insufficient_budget")
            reservation = budget_state.update(root, "reserve", candidate)
            self.assertEqual(reservation["action"], "reserve")
            self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "resume_reserved")
            self.assertEqual(json.loads(state_file.read_text())["research_campaign"]["attempts"], [])
            spec = {"channel": "local_slurm", "owner": "onescience-trainer", "local_work_dir": ".",
                    "target": {"script": "train.sh"}, "resume_manifest_path": "run.json",
                    "preflight_passed": True, "execution_readiness": "ready", "preflight_status": "passed",
                    "configuration_fingerprint": "a" * 64, "required_artifacts": ["metrics.json"]}
            journal = Journal(root, "experiment", "train", 1)
            with self.assertRaisesRegex(ValueError, "persisted reservation"):
                journal.submit(spec)
            spec["budget"] = {"campaign": reservation["campaign_budget"]}
            spec["campaign_admission"] = {**reservation["campaign_admission"], "split_id": "wrong"}
            with self.assertRaisesRegex(ValueError, "does not match"):
                journal.submit(spec)
            spec["campaign_admission"] = reservation["campaign_admission"]
            unsupported = {**spec, "channel": "ssh_direct",
                           "target": {"host": "remote", "work_dir": "/work", "script": "train.sh"}}
            with self.assertRaisesRegex(ValueError, "requires local direct execution or native Slurm"):
                journal.submit(unsupported)
            script = "#!/bin/bash\n#SBATCH --time=00:05:00\ntrue\n"
            with patch.object(job_backend, "prepare", return_value=script), patch.object(job_backend, "submit") as dispatch, \
                    patch.object(job_backend, "observe") as observe, patch.object(job_backend, "campaign_elapsed") as elapsed:
                dispatch.return_value = None
                observe.return_value = {"execution_state": "unknown", "source": "slurm_lookup"}
                first, _ = journal.submit(spec)
                self.assertEqual(first["campaign_limit_minutes"], 2)
                self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "observe")
                release_requested = {**candidate, "release_if_unsubmitted": True}
                self.assertEqual(budget_state.update(root, "settle", release_requested)["action"], "observe")
                self.assertEqual(budget_state.update(root, "snapshot", {})["charged_cost"], 125)
                observe.return_value = {"execution_state": "succeeded", "source": "sacct", "exit_code": 0,
                                        "identity": {"job_id": "123", "cluster": None}}
                elapsed.return_value = None
                Journal(root, "experiment", "train", 1).submit(spec)
                dispatch.assert_called_once()
                unsettled = budget_state.update(root, "settle", candidate)
                self.assertEqual(unsettled["status"], "collecting")
                self.assertIsNone(unsettled["actual_cost"])
                self.assertEqual(unsettled["charged_cost"], 125)
                elapsed.return_value = 45
                journal.observe()
                collecting = budget_state.update(root, "settle", candidate)
                self.assertEqual(collecting["action"], "observe")
                self.assertEqual(collecting["charged_cost"], 45)
                self.assertEqual(budget_state.update(root, "snapshot", {})["remaining"], 195)
                retry = {**candidate, "attempt": 2, "retry_authorized": True}
                self.assertEqual(budget_state.update(root, "reserve", retry)["action"], "observe")
                reopened = {**candidate, "trial_id": "another", "step_id": "another",
                            "configuration_fingerprint": "b" * 64}
                self.assertEqual(budget_state.update(root, "reserve", reopened)["action"], "reserve")
                (root / "metrics.json").write_text("{}", encoding="utf-8")
                journal.observe()
                settled = budget_state.update(root, "settle", candidate)
                self.assertEqual((settled["status"], settled["charged_cost"]), ("completed", 45))
                self.assertEqual(budget_state.update(root, "reserve", candidate)["action"], "reuse")

    def test_migrates_failed_trial_and_preserves_original_identity(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / ".onescience").mkdir()
            state_file = root / ".onescience/task_state.json"
            self.state["budget"] = {"unit": "wall-seconds", "cap": 360, "confirmation_reserve": 60}
            candidate = {**self.candidate, "budget_unit": "wall-seconds", "max_cost": 60,
                         "step_id": "train", "configuration_fingerprint": "c" * 64}
            self.state["attempts"] = [{**candidate, "status": "reserved"}]
            task = {"task_id": "experiment", "completion_scope": "scientific_result",
                    "execution_flags": {"training_allowed": True}, "research_campaign": self.state}
            state_file.write_text(json.dumps(task))
            journal = Journal(root, "experiment", "train", 1)
            journal.path.parent.mkdir(parents=True)
            journal.save({**journal.key, "owner": "onescience-trainer", "configuration_fingerprint": "c" * 64,
                          "budget": {"campaign": {"trial_id": "train", "max_cost": 60, "budget_unit": "wall-seconds"}},
                          "identity": {"job_id": "501"}, "execution_state": "timed_out", "submission_state": "submitted",
                          "exit_code": None, "status_source": "sacct", "logs": {}, "artifacts": [],
                          "campaign_actual_cost": 62})
            self.assertEqual(budget_state.update(root, "settle", candidate)["charged_cost"], 62)
            snapshot = budget_state.update(root, "snapshot", {})
            attempt, = snapshot["attempts"]
            self.assertEqual(attempt["runtime"]["identity"], {"job_id": "501"})
            self.assertEqual(attempt["failure"], {"reason": "timed_out", "result_identity": "not_a_result"})
            self.assertEqual(snapshot["remaining"], 298)
            renamed = {**candidate, "trial_id": "renamed", "step_id": "another-step"}
            self.assertEqual(budget_state.update(root, "reserve", renamed)["reason"], "duplicate_configuration")
            retry = {**candidate, "attempt": 2, "retry_authorized": True}
            self.assertEqual(budget_state.update(root, "reserve", retry)["action"], "reserve")
            self.assertEqual(json.loads(state_file.read_text())["research_campaign"]["attempts"][0]["status"], "reserved")

    def test_campaign_checks_the_rendered_slurm_limit_against_the_plan(self):
        root, state_file, task, candidate, spec = self.trial_workspace()
        task["research_campaign"]["trial_minimum_costs"] = {"train": 100}
        state_file.write_text(json.dumps(task), encoding="utf-8")
        (root / "train.sh").write_text("#!/bin/bash\n#SBATCH --time=00:01:00\ntrue\n", encoding="utf-8")
        reservation = budget_state.update(root, "reserve", candidate)
        self.assertEqual(reservation["campaign_admission"]["minimum_trial_cost"], 100)
        with patch.object(job_backend, "submit") as submit:
            with self.assertRaisesRegex(ValueError, "effective Slurm time limit"):
                Journal(root, "experiment", "train", 1).submit({
                    **spec, "campaign_admission": reservation["campaign_admission"],
                    "budget": {"campaign": reservation["campaign_budget"]},
                })
        submit.assert_not_called()

    def test_campaign_slurm_enforces_limit_on_command_and_rejects_array(self):
        with self.assertRaisesRegex(ValueError, "unsupported Slurm directive"):
            job_backend.campaign_limit_minutes("#SBATCH --array=1-5\ntrue\n", 125)
        with patch.object(job_backend, "command", return_value=None) as command:
            job_backend.submit({"target": {"work_dir": "/work", "script": "train.sh"}, "identity": None,
                               "channel": "local_slurm", "job_name": "trial", "marker": "marker",
                               "campaign_limit_minutes": 2}, "#!/bin/bash\ntrue\n")
            self.assertIn("--time=2", command.call_args.args[1])
            self.assertIn("--no-requeue", command.call_args.args[1])
            self.assertIn("timeout --signal=KILL 120s", command.call_args.kwargs["stdin"])


class ShortTrialTest(unittest.TestCase):
    def fit(self, overrides, split="dev", seed=7):
        spec = {"baseline_config": {"depth": 1, "width": 2, "micro_batch": 6, "learning_rate": 0.05,
                                    "optimizer": "sgd"}, "overrides": overrides,
                "code_id": "tiny_mlp", "dataset_id": "fixture", "protocol_id": "regression",
                "split_id": split, "evaluator_id": "mae", "seed": seed, "start_id": "seeded_uniform"}
        prepared = trainer_trial.prepare(spec)
        config = prepared["configuration"]["effective_config"]
        rng = random.Random(seed)
        sizes = [1] + [config["width"]] * config["depth"] + [1]
        weights = [[[rng.uniform(-0.6, 0.6) for _ in range(incoming + 1)] for _ in range(outgoing)]
                   for incoming, outgoing in zip(sizes[:-1], sizes[1:])]
        momentum = 0.8 if config["optimizer"] == "momentum" else 0.0

        def zero_like_weights():
            return [[[0.0] * len(neuron) for neuron in layer] for layer in weights]

        def forward(value):
            activations = [[value]]
            for index, layer in enumerate(weights):
                inputs = [*activations[-1], 1.0]
                outputs = [sum(weight * feature for weight, feature in zip(neuron, inputs)) for neuron in layer]
                activations.append([math.tanh(output) for output in outputs] if index < len(weights) - 1 else outputs)
            return activations

        velocity = zero_like_weights()
        training = [-0.75, -0.5, -0.25, 0.25, 0.5, 0.75]
        validation = [-1.0, -0.4, 0.4, 1.0] if split == "dev" else [-0.9, -0.3, 0.3, 0.9]
        started = time.perf_counter()
        for step in range(200):
            batch = [training[(step * config["micro_batch"] + offset) % len(training)]
                     for offset in range(config["micro_batch"])]
            gradients = zero_like_weights()
            for value in batch:
                activations = forward(value)
                deltas = [activations[-1][0] - value ** 2]
                for index in reversed(range(len(weights))):
                    inputs = activations[index]
                    for neuron, delta in zip(gradients[index], deltas):
                        for feature_index, feature in enumerate([*inputs, 1.0]):
                            neuron[feature_index] += delta * feature
                    deltas = [(1 - feature ** 2) * sum(neuron[feature_index] * delta
                               for neuron, delta in zip(weights[index], deltas))
                              for feature_index, feature in enumerate(inputs)]
            for layer, previous, gradients_layer in zip(weights, velocity, gradients):
                for neuron, previous_neuron, gradients_neuron in zip(layer, previous, gradients_layer):
                    for index, gradient in enumerate(gradients_neuron):
                        previous_neuron[index] = momentum * previous_neuron[index] + gradient / len(batch)
                        neuron[index] -= config["learning_rate"] * previous_neuron[index]
        training_seconds = time.perf_counter() - started
        loss = sum(abs(forward(value)[-1][0] - value ** 2) for value in validation) / len(validation)
        observed = {"configuration": prepared["configuration"], "status": "completed", "hardware_id": "cpu",
                    "clock_id": "perf_counter_training_only", "points": [{"training_seconds": training_seconds,
                    "optimizer_steps": 200, "seen_units": 200 * config["micro_batch"], "metrics": {"mae": loss},
                    "constraints": {"finite": math.isfinite(loss)}}]}
        return prepared, observed

    def test_result_requires_the_approved_minimum_training_progress(self):
        prepared, observed = self.fit({})
        prepared["minimum_progress"] = {"optimizer_steps": 40000}
        with self.assertRaisesRegex(ValueError, "optimizer_steps 200 < 40000"):
            trainer_trial.verify_result(prepared, observed)
        prepared["minimum_progress"] = {"optimizer_steps": 200}
        self.assertEqual(trainer_trial.verify_result(prepared, observed)["status"], "completed")

    def test_cpu_variants_compare_on_same_progress_and_keep_failed_denominator(self):
        baseline = trainer_trial.verify_result(*self.fit({}))
        spec = {"axis": "optimizer_steps", "target": 200, "tolerance": 0, "minimum_optimizer_steps": 100,
                "metric": "mae", "direction": "min", "required_constraints": ["finite"],
                "allowed_config_changes": ["width"]}
        for factor, value in (("width", 3), ("depth", 2), ("micro_batch", 3), ("optimizer", "momentum")):
            with self.subTest(factor=factor):
                candidate = trainer_trial.verify_result(*self.fit({factor: value}))
                pair = {"pair_id": factor, "baseline": baseline, "candidate": candidate}
                isolated = short_trials.compare([pair], {**spec, "allowed_config_changes": [factor]})
                self.assertEqual(isolated["pairs"][0]["changed_configuration_keys"], [factor])
                self.assertNotEqual(isolated["pairs"][0]["improvement"], 0)
                if factor == "micro_batch":
                    self.assertNotEqual(baseline["points"][0]["seen_units"], candidate["points"][0]["seen_units"])
        variants = [("width", {"width": 3}), ("mixed", {"width": 3, "optimizer": "momentum"})]
        pairs = [{"pair_id": identity, "baseline": baseline,
                  "candidate": trainer_trial.verify_result(*self.fit(overrides))} for identity, overrides in variants]
        pairs.append({"pair_id": "failure", "baseline": baseline, "candidate": {"status": "failed"}})
        report = short_trials.compare(pairs, spec)
        self.assertEqual(report["comparable_pairs"], 1)
        self.assertEqual(report["excluded_pairs"], 2)
        self.assertEqual(report["pairs"][1]["reason"], "unplanned_configuration_difference")
        self.assertEqual(report["pairs"][2]["reason"], "incomplete_or_failed_run")
        self.assertNotIn("improvement", report["pairs"][2])
        time_spec = {**spec, "axis": "training_seconds", "target": 0, "tolerance": 0}
        self.assertEqual(short_trials.compare(pairs[:1], time_spec)["pairs"][0]["reason"], "no_valid_checkpoint")
        time_spec["tolerance"] = max(run["points"][0]["training_seconds"]
                                     for run in (pairs[0]["baseline"], pairs[0]["candidate"]))
        self.assertEqual(short_trials.compare(pairs[:1], time_spec)["comparable_pairs"], 1)
        mismatched = {**pairs[0], "candidate": {**pairs[0]["candidate"], "clock_id": "elapsed_wallclock"}}
        self.assertEqual(short_trials.compare([mismatched], time_spec)["pairs"][0]["reason"],
                         "comparison_identity_mismatch")

    def test_rejects_unapplied_configuration_and_cross_split_comparison(self):
        prepared, observed = self.fit({"width": 3})
        _, wrong = self.fit({})
        with self.assertRaisesRegex(ValueError, "did not use the approved configuration"):
            trainer_trial.verify_result(prepared, wrong)
        baseline = trainer_trial.verify_result(prepared, observed)
        cross_split = trainer_trial.verify_result(*self.fit({"width": 3}, "test"))
        spec = {"axis": "optimizer_steps", "target": 200, "tolerance": 0, "minimum_optimizer_steps": 100,
                "metric": "mae", "direction": "min"}
        report = short_trials.compare([{"pair_id": "different_split", "baseline": baseline,
                                        "candidate": cross_split}], spec)
        self.assertEqual(report["pairs"][0]["reason"], "comparison_identity_mismatch")


class EvidenceTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        artifacts = []
        for kind in ("config", "raw_result", "figure"):
            source = self.root / kind
            source.write_text(kind, encoding="utf-8")
            artifacts.append({"id": kind, "path": kind, "kind": kind, "sha256": compiler.digest(source)})
        artifacts[-1]["derived_from"] = ["raw_result"]
        run = {"status": "completed", "result_identity": "research_result", "split_role": "exploration",
               "protocol_id": "p", "split_id": "dev", "code_id": "code", "data_id": "data", "environment_id": "env",
               "config_id": "config", "raw_result_id": "raw_result"}
        self.request = {"question": "Does factor improve validation?", "artifacts": artifacts,
                        "runs": [{**run, "id": "candidate"}, {**run, "id": "baseline"}],
                        "claims": [{"id": "effect", "kind": "exploratory", "statement": "Candidate changes metric.",
                                    "candidate_run": "candidate", "baseline_run": "baseline", "artifact_ids": ["figure"]}]}

    def compile(self):
        return compiler.compile_evidence(self.request, self.root)[0]["claims"][0]

    def test_compilation_cli_defaults_to_evidence_and_exports_draft_on_request(self):
        request = self.root / "request.json"
        request.write_text(compiler.json_text(self.request), encoding="utf-8")
        output = self.root / "compiled"
        command = [sys.executable, "-B", compiler.__file__, "--request", str(request),
                   "--artifact-root", str(self.root)]
        completed = subprocess.run(command + ["--output-dir", str(output)],
                                   check=True, text=True, capture_output=True)
        receipt = json.loads(completed.stdout)
        self.assertEqual(set(receipt), {"status", "artifacts"})
        self.assertEqual({row.name for row in output.iterdir()}, {"claim_evidence.json", "evidence_index.json"})
        for row in receipt["artifacts"]:
            self.assertEqual(row["sha256"], compiler.digest(Path(row["path"])))
        exported = self.root / "exported"
        subprocess.run(command + ["--output-dir", str(exported), "--draft-report", "--manifest"],
                       check=True, text=True, capture_output=True)
        manifest = json.loads((exported / "report_manifest.json").read_bytes())
        self.assertEqual(set(manifest), {"schema_version", "files", "sources"})
        self.assertEqual({Path(row["path"]).name for row in manifest["files"]},
                         {"claim_evidence.json", "evidence_index.json", "research_report.md"})
        for row in manifest["files"]:
            self.assertEqual(row["sha256"], compiler.digest(Path(row["path"])))

    def test_complete_structure_still_requires_review(self):
        package, evidence = compiler.compile_evidence(self.request, self.root)
        self.assertEqual(package["claims"][0]["state"], "pending_review")
        self.assertEqual(package["evidence_index_sha256"], hashlib.sha256(compiler.json_text(evidence).encode()).hexdigest())
        self.assertNotIn("## 可复现性说明", compiler.report(package))
        (self.root / "raw_result").write_text("changed", encoding="utf-8")
        self.assertIn("missing_or_unverified_evidence", self.compile()["issues"])

    def test_reproducibility_requires_evidence_for_values_and_access(self):
        self.request["runs"][0]["reproducibility"] = {
            "seed": {"value": "0", "artifact_id": "config"},
            "compute": {"value": "planned GPU", "artifact_id": "missing-manifest"},
            "checkpoint": {"availability": "public"},
        }
        package, _ = compiler.compile_evidence(self.request, self.root)
        records = package["runs"][0]["reproducibility"]
        self.assertEqual(records["seed"], {"value": "0", "artifact_id": "config"})
        self.assertEqual(records["compute"], {})
        self.assertEqual(records["checkpoint"], {})
        draft = compiler.report(package)
        self.assertIn("算力：未核实", draft)
        self.assertIn("运行环境：缺失", draft)
        self.assertNotIn("planned GPU", draft)
        self.assertNotIn("已公开", draft)
        self.assertEqual(package["claims"][0]["state"], "pending_review")

    def test_exploration_is_not_generalization(self):
        self.request["claims"][0]["kind"] = "generalization"
        self.assertIn("scope_mismatch", self.compile()["issues"])

    def test_failed_run_is_not_negative_result(self):
        self.request["claims"][0]["kind"] = "negative"
        self.request["runs"][0]["status"] = "failed"
        self.assertIn("failed_as_negative", self.compile()["issues"])

    def test_path_escape_and_cycles_fail(self):
        self.request["artifacts"][-1]["derived_from"] = ["figure"]
        with self.assertRaisesRegex(ValueError, "cyclic"):
            self.compile()
        self.request["artifacts"][-1]["path"] = "../unauthorized"
        with self.assertRaisesRegex(ValueError, "escapes"):
            self.compile()

    def test_review_narrow_and_structural_failure_cannot_promote(self):
        package, index = compiler.compile_evidence(self.request, self.root)
        claims = package["claims"]
        claims.append({**claims[0], "id": "insufficient", "state": "insufficient", "issues": ["scope_mismatch"]})
        payload = json.dumps(package).encode()
        review = {"evidence_package_sha256": hashlib.sha256(payload).hexdigest(),
                  "claims": [
            {"claim_id": "effect", "decision": "narrow", "issues": [], "reason": "only subset measured",
             "artifact_ids": ["figure", "config", "raw_result"], "recommended_check": "limit population"},
            {"claim_id": "insufficient", "decision": "accept", "issues": [], "reason": "irrelevant approval",
             "artifact_ids": [], "recommended_check": None},
        ]}
        index_bytes = compiler.json_text(index).encode()
        self.assertEqual(gate.reviewed_claims(payload, index_bytes, review, self.root)["review_accepted_ids"], [])
        review["claims"][0]["decision"] = "accept"
        self.assertEqual(gate.reviewed_claims(payload, index_bytes, review, self.root)["review_accepted_ids"], ["effect"])
        with self.assertRaisesRegex(ValueError, "not bound"):
            gate.reviewed_claims(payload + b" ", index_bytes, review, self.root)
        with self.assertRaisesRegex(ValueError, "index fingerprint"):
            gate.reviewed_claims(payload, index_bytes + b" ", review, self.root)
        accepted_claim = review["claims"][0]
        accepted_claim.pop("issues")
        accepted_claim.pop("recommended_check")
        self.assertEqual(gate.reviewed_claims(payload, index_bytes, review, self.root)["review_accepted_ids"], ["effect"])
        accepted_claim["issues"] = [{"code": "confounded", "severity": "blocking"}]
        self.assertEqual(gate.reviewed_claims(payload, index_bytes, review, self.root)["review_accepted_ids"], [])
        accepted_claim.pop("issues")
        accepted_claim["decision"] = "request_control"
        with self.assertRaisesRegex(ValueError, "recommended_check"):
            gate.reviewed_claims(payload, index_bytes, review, self.root)
        accepted_claim["decision"] = "accept"
        saved = accepted_claim.pop("artifact_ids")
        with self.assertRaisesRegex(KeyError, "artifact_ids"):
            gate.reviewed_claims(payload, index_bytes, review, self.root)
        accepted_claim["artifact_ids"] = saved
        (self.root / "raw_result").write_text("changed", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "fingerprint changed"):
            gate.reviewed_claims(payload, index_bytes, review, self.root)

    def test_confirmed_claims_survive_non_scientific_delivery_and_failed_exploration(self):
        self.request["runs"] += [{**run, "id": f"{run['id']}-confirm", "split_role": "confirmation", "split_id": "test"}
                                 for run in self.request["runs"]]
        self.request["runs"].append({**self.request["runs"][0], "id": "failed-variant", "status": "failed"})
        access_record = self.root / "release-receipt"
        access_record.write_text("verified fixture release", encoding="utf-8")
        self.request["artifacts"].append({"id": "release-receipt", "path": access_record.name,
                                          "kind": "decision_record", "sha256": compiler.digest(access_record)})
        self.request["runs"][2]["reproducibility"] = {
            "checkpoint": {"availability": "public", "availability_artifact_id": "release-receipt"},
        }
        self.request["claims"].append({**self.request["claims"][0], "id": "confirmed-effect", "kind": "comparative",
                                       "candidate_run": "candidate-confirm", "baseline_run": "baseline-confirm"})
        package, index = compiler.compile_evidence(self.request, self.root)
        review = {"evidence_package_sha256": gate.digest(compiler.json_text(package).encode()),
                  "claims": [{"claim_id": claim["id"], "decision": "accept", "issues": [], "reason": "fixture",
                              "recommended_check": None, "artifact_ids": ["figure", "config", "raw_result"]}
                             for claim in self.request["claims"]]}
        bindings = {"evidence_compile": {"step_id": "compile", "attempt": 1},
                    "review_dispatch": {"step_id": "review", "attempt": 1, "task_id": "task",
                                        "context_mode": "native_isolated",
                                        "evidence_package_sha256": review["evidence_package_sha256"]}}
        campaign = {**bindings, "selection_frozen": True, "protocol": {"protocol_id": "p", "confirmation_split": "test"},
                    "validated_claim_ids": ["effect", "confirmed-effect"], "required_claim_ids": ["confirmed-effect"],
                    "validated_claims_evidence_sha256": review["evidence_package_sha256"]}
        state = {"task_id": "task", "research_campaign": campaign, "observations": [], "artifacts": []}
        for filename, contents, step, owner in (("package.json", package, "compile", "onescience-report-generator"),
                                                 ("index.json", index, "compile", "onescience-report-generator"),
                                                 ("review.json", review, "review", "onescience-research-review")):
            path = self.root / filename
            path.write_bytes(compiler.json_text(contents).encode())
            state["artifacts"].append({"step_id": step, "attempt": 1, "produced_by": owner,
                                       "path": filename, "sha256": compiler.digest(path)})
            state["observations"].append({"step_id": step, "attempt": 1, "source_skill": owner, "status": "success",
                                          "result_identity": "not_a_result"})
        paths = [self.root / name for name in ("package.json", "index.json", "review.json")]
        _, outcome = gate.finalize(state, self.root, *paths, self.root)
        self.assertEqual(outcome["confirmed_ids"], ["confirmed-effect"])
        self.assertEqual(outcome["exploratory_ids"], ["effect"])
        self.assertTrue(outcome["scientific_criteria_met"])
        self.assertIn("`failed-variant`：failed", gate.final_report(package, outcome))
        (self.root / ".onescience").mkdir()
        (self.root / ".onescience/task_state.json").write_text(json.dumps(state), encoding="utf-8")
        report = self.root / "final.md"
        command = [sys.executable, "-B", gate.__file__, str(paths[0]), "--review", str(paths[2]),
                   "--evidence-index", str(paths[1]), "--artifact-root", str(self.root), "--workspace", str(self.root)]
        completed = subprocess.run(command + ["--final-report", str(report)],
                                   check=True, text=True, capture_output=True)
        receipt = json.loads(completed.stdout)
        self.assertEqual(set(receipt), {"status", "artifacts"})
        outcome_path = report.with_suffix(".outcome.json")
        delivery = json.loads(outcome_path.read_bytes())
        self.assertEqual(delivery["confirmed_ids"], ["confirmed-effect"])
        self.assertTrue(delivery["scientific_criteria_met"])
        self.assertNotIn("review_accepted_ids", delivery)
        self.assertFalse((self.root / "report_manifest.json").exists())
        self.assertEqual({Path(row["path"]).name for row in receipt["artifacts"]}, {report.name, outcome_path.name})
        for row in receipt["artifacts"]:
            self.assertEqual(row["sha256"], compiler.digest(Path(row["path"])))
        protected_index = paths[1].read_bytes()
        rejected_report = self.root / "rejected.md"
        rejected = subprocess.run(command + ["--final-report", str(rejected_report), "--outcome", str(paths[1])],
                                  text=True, capture_output=True)
        self.assertNotEqual(rejected.returncode, 0)
        self.assertFalse(rejected_report.exists())
        self.assertEqual(paths[1].read_bytes(), protected_index)
        self.assertIn("## 关键发现", report.read_text(encoding="utf-8"))
        self.assertIn("可用性：已公开（`release-receipt`）", report.read_text(encoding="utf-8"))
        access_record.write_text("changed after compilation", encoding="utf-8")
        updated_report = self.root / "after-change.md"
        subprocess.run(command + ["--final-report", str(updated_report), "--manifest", str(self.root / "after-change-manifest.json")], check=True, text=True, capture_output=True)
        exported = json.loads((self.root / "after-change-manifest.json").read_bytes())
        self.assertEqual(set(exported), {"schema_version", "files", "sources"})
        self.assertNotIn("已公开", updated_report.read_text(encoding="utf-8"))
        campaign["validated_claims_evidence_sha256"] = "stale"
        self.assertFalse(gate.finalize(state, self.root, *paths, self.root)[1]["scientific_criteria_met"])
        for field, bad_value in (("context_mode", "same_context"), ("step_id", "compile"),
                                 ("evidence_package_sha256", "stale")):
            with self.subTest(review_binding=field), patch.dict(campaign["review_dispatch"], {field: bad_value}):
                with self.assertRaisesRegex(ValueError, "no independent review dispatch"):
                    gate.finalize(state, self.root, *paths, self.root)
        with patch.dict(state["observations"][0], {"source_skill": "onescience-data-analyzer"}), patch.dict(
            state["observations"][1], {"source_skill": "onescience-data-analyzer"}
        ):
            with self.assertRaisesRegex(ValueError, "no accepted step observation for onescience-report-generator"):
                gate.finalize(state, self.root, *paths, self.root)
        with patch.dict(state["artifacts"][1], {"produced_by": "onescience-data-analyzer"}):
            with self.assertRaisesRegex(ValueError, "not bound to an accepted step artifact: index.json"):
                gate.finalize(state, self.root, *paths, self.root)
        state["observations"][-1]["source_skill"] = "onescience-data-analyzer"
        with self.assertRaisesRegex(ValueError, "no accepted step observation"):
            gate.finalize(state, self.root, *paths, self.root)


class EvaluationTest(unittest.TestCase):
    def test_cli_one_summary_and_optional_sample_export(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            labels, predictions, request_path = [root / name for name in ("labels.csv", "predictions.csv", "request.json")]
            labels.write_text("sample_id,target\none,1\ntwo,2\n", encoding="utf-8")
            predictions.write_text("sample_id,prediction\none,1.5\n", encoding="utf-8")
            request_path.write_text(json.dumps({"protocol_id": "frozen", "model_id": "model", "metric": "mae",
                                               "unrelated_notes": "do not echo unrelated input context",
                                               "split_sha256": compiler.digest(labels),
                                               "predictions_sha256": compiler.digest(predictions)}), encoding="utf-8")
            command = [sys.executable, "-B", scorer.__file__, str(request_path), str(labels), str(predictions)]
            summary_dir, detail_dir = root / "summary", root / "details"
            subprocess.run(command + [str(summary_dir)], check=True, capture_output=True)
            self.assertEqual({item.name for item in summary_dir.iterdir()}, {"experiment_evaluation.json"})
            summary = json.loads((summary_dir / "experiment_evaluation.json").read_bytes())
            self.assertEqual(summary["scope"], "fixed_predictions")
            self.assertNotIn("unrelated_notes", summary)
            self.assertNotIn("groups", summary)
            self.assertEqual(summary["overall"], {"expected": 2, "scored": 1, "failed": 1, "value_on_scored": 0.5})
            subprocess.run(command + [str(detail_dir), "--sample-results"], check=True, capture_output=True)
            detail = json.loads((detail_dir / "experiment_evaluation.json").read_bytes())
            reference = detail["sample_results_ref"]
            self.assertEqual(reference["sha256"], compiler.digest(detail_dir / reference["path"]))
            self.assertEqual(len(json.loads((detail_dir / reference["path"]).read_bytes())), 2)
            self.assertFalse((detail_dir / "evaluation_manifest.json").exists())

    def test_failures_stay_in_denominator_and_hash_checked(self):
        with tempfile.TemporaryDirectory() as temporary:
            label_path = Path(temporary) / "truth.csv"
            predictions = Path(temporary) / "predictions.csv"
            label_path.write_text("sample_id,target,group\nfirst,0,a\nsecond,1,b\nthird,2,b\n", encoding="utf-8")
            predictions.write_text("sample_id,prediction\nfirst,2\nsecond,nan\n", encoding="utf-8")
            request = {"protocol_id": "fixed", "model_id": "model", "metric": "rmse",
                       "split_sha256": compiler.digest(label_path), "predictions_sha256": compiler.digest(predictions)}
            manifest, results = scorer.score(request, label_path, predictions)
            self.assertEqual(manifest["overall"], {"expected": 3, "scored": 1, "failed": 2, "value_on_scored": 2.0})
            self.assertIsNone(manifest["groups"]["b"]["value_on_scored"])
            self.assertEqual(len(results), 3)
            predictions.write_text("changed", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "fingerprint mismatch"):
                scorer.score(request, label_path, predictions)

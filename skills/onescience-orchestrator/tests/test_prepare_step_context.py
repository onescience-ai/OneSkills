"""Verify lossless step projection and task boundary enforcement."""

import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from types import SimpleNamespace
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/prepare_step_context.py"
SPEC = importlib.util.spec_from_file_location("prepare_step_context", SCRIPT)
context = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(context)


class ExecutionSiteTest(unittest.TestCase):
    def test_legacy_policies_are_not_projected_or_required(self):
        policy = {"write_root": "/work", "read_only": ["/data/reference"]}
        state = {"task_id": "task", "user_goal": "prepare data", "output_root": "/work/task",
                 "task_filesystem": policy, "task_filesystem_required": True}
        step = {"step_id": "prep", "execution_skill": "onescience-data-standardizer", "step_goal": "prepare",
                "task_filesystem": policy, "inputs": {"remote_task_filesystem": policy, "data": "/data"}}
        for current in (state, {**state, "task_filesystem": None}):
            prepared = context.prepare(current, step)["step_handoff"]
            self.assertNotIn("task_filesystem", prepared)
            self.assertEqual(prepared["inputs"], {"data": "/data"})
            self.assertEqual(prepared["output_root"], "/work/task")

    def test_config_is_required_and_reused_until_the_target_changes(self):
        self.check_site_binding(shared=False)

    def test_verified_site_in_shared_workspace(self):
        self.check_site_binding(shared=True)

    def test_shared_state_cannot_inherit_another_task_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            workspace = Path(directory)
            other = context.task_state_path(workspace, "other", initialize=True)
            own = context.task_state_path(workspace, "own", initialize=True)
            state = {"task_id": "own", "output_root": directory, "user_goal": "prepare data"}
            step = {"step_id": "prepare", "execution_skill": "onescience-coder", "step_goal": "prepare"}
            prepared = context.prepare(state, step)["step_handoff"]
            self.assertEqual(prepared["task_state_path"], str(own))
            with self.assertRaisesRegex(ValueError, "different task"):
                context.prepare({**state, "task_state_path": str(other)}, step)
            with self.assertRaisesRegex(ValueError, "different task"):
                context.prepare(state, {**step, "task_context": {"task_dir": str(other.parent)}})

    def check_site_binding(self, *, shared):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        workspace = Path(directory.name)
        task = workspace
        if shared:
            task = context.task_state_path(workspace, "sites", initialize=True).parent
        installer_path = SCRIPT.parents[2] / "onescience-installer/scripts/task_environment.py"
        installer_spec = importlib.util.spec_from_file_location("task_environment", installer_path)
        installer = importlib.util.module_from_spec(installer_spec)
        installer_spec.loader.exec_module(installer)
        with patch.object(sys, "path", sys.path.copy()):
            runsite = installer.runsite_helpers()
        request = task / "request.json"
        request.write_text(json.dumps({"run_site": "local", "accelerator_kind": "cpu", "environment_mode": "direct",
                                       "user_cpu_request": "local_cpu"}))
        args = SimpleNamespace(task_dir=str(task), input=str(request), config_path=None,
                               verify=False, inspect=False)
        facts = {"deployment": "unknown", "source": "unit test", "host": "local1", "slurm": False,
                 "cpu_arch": "x86_64", "cpu_count": 2, "memory_gib": 4}
        state = {"task_id": "sites", "user_goal": "prepare inputs and run locally on CPU", "output_root": str(workspace)}

        def prepare_step(step_id, skill):
            state["active_step"] = {"step_id": step_id, "execution_site_required": True}
            return context.prepare(state, {"step_id": step_id, "execution_skill": skill,
                                           "step_goal": "run workload"})["step_handoff"]["inputs"]

        with self.assertRaisesRegex(ValueError, "verified execution_site"):
            prepare_step("prepare", "onescience-runtime")
        for owner in ("onescience-data-analyzer", "onescience-trainer", "onescience-infer"):
            with self.subTest(owner=owner), self.assertRaisesRegex(ValueError, "dispatched to onescience-runtime"):
                prepare_step("execute", owner)
        with patch.object(runsite, "local_facts", return_value=facts) as probe, redirect_stdout(StringIO()):
            runsite.cmd_auto(args)
            config, _, site = installer.read_runsite(runsite, task)
            self.assertTrue(config.is_file())
            report = {"status": "success", "site_config_sha256": site["config_sha256"],
                      "conda": {"enabled": True, "env_name": "science", "env_prefix": "/opt/science",
                                "activate_script": "conda activate /opt/science"},
                      "probe": {"status": "success", "prefix": "/opt/science",
                                "python": "/opt/science/bin/python", "modules": ["onescience"]}}
            state["execution_site"] = installer.bind_environment(runsite, task, report)["binding"]
            self.assertEqual(prepare_step("prepare", "onescience-runtime")["config_path"], str(config))
            self.assertEqual(prepare_step("process", "onescience-runtime")["target_identity"]["host"], "local1")
            self.assertEqual(prepare_step("infer", "onescience-runtime")["config_path"], str(config))
            probe.assert_called_once()

            original = config.read_text()
            config.unlink()
            with self.assertRaisesRegex(ValueError, "configuration is missing"):
                prepare_step("train", "onescience-runtime")
            config.write_text(original)
            facts["host"] = "local2"
            runsite.cmd_auto(args)
            with self.assertRaisesRegex(ValueError, "does not match"):
                prepare_step("train", "onescience-runtime")
            _, _, new_site = installer.read_runsite(runsite, task)
            report["site_config_sha256"] = new_site["config_sha256"]
            state["execution_site"] = installer.bind_environment(runsite, task, report)["binding"]
            self.assertEqual(prepare_step("train", "onescience-runtime")["target_identity"]["host"], "local2")
            self.assertEqual(json.loads(config.read_text())["runtime"]["conda"], report["conda"])

    def test_routing_checks_explicit_submissions_but_not_preparation_or_observation(self):
        state = {"task_id": "routing", "user_goal": "prepare and run data processing"}
        handoff = {"step_id": "process", "step_goal": "launch the prepared entry",
                   "execution_skill": "onescience-data-analyzer",
                   "inputs": {"job_control": {"action": "submit_only"}}}
        with self.assertRaisesRegex(ValueError, "dispatched to onescience-runtime"):
            context.prepare(state, handoff)
        handoff["execution_skill"] = "onescience-runtime"
        with self.assertRaisesRegex(ValueError, "verified execution_site"):
            context.prepare(state, handoff)
        handoff["inputs"]["job_control"]["action"] = "observe"
        self.assertEqual(context.prepare(state, handoff)["step_handoff"]["inputs"], handoff["inputs"])
        handoff["execution_skill"] = "onescience-coder"
        handoff["inputs"] = {"runnable_entry": "process.py"}
        self.assertEqual(context.prepare(state, handoff)["step_handoff"]["inputs"], handoff["inputs"])


class StepContextTest(unittest.TestCase):
    def setUp(self):
        self.state = {
            "task_id": "case1", "user_goal": "实现精确接口", "output_root": "/tmp/task",
            "constraints": ["只改 model.py", "不得训练"],
            "execution_flags": {"training_allowed": False, "autonomous_mode": True},
            "completion_scope": "code_delivery",
            "requirement_ledger": [
                {"id": "no_train", "scope": "global", "requirement": "禁止 optimizer update"},
                {"id": "api", "requirement": "forward(self, x, mask=None)",
                 "implementation_target": "Model.forward", "verification": "keyword call", "status": "pending"},
                {"id": "other", "requirement": "后续绘图"}],
            "artifacts": [{"artifact_id": "spec", "path": "/unread/spec.md", "sha256": "abc"},
                          {"artifact_id": "old_log", "path": "/unread/old.log"}],
            "resource_results": [{"resource_result_id": "usage", "task_id": "case1",
                                  "matched_resources": [{"path": "/unread/assets/spec.md",
                                                         "content": "exact shape (B,N,C); strict=True"}]}],
            "events": ["irrelevant history " * 1000],
            "active_skill_context": "previous skill " * 1000,
        }
        self.handoff = {"step_id": "s2", "execution_skill": "onescience-coder", "step_goal": "实现模型",
                        "inputs": {"kwargs": {"x": [1, 2], "mask": None}, "dtype": "float32"},
                        "context_selection": {"requirement_ids": ["api"], "artifact_ids": ["spec"],
                                              "resource_result_ids": ["usage"]}}

    def test_projection_preserves_exact_contract_and_excludes_history(self):
        original = copy.deepcopy(self.state)
        result = context.prepare(self.state, {"step_handoff": self.handoff})["step_handoff"]
        self.assertEqual(result["inputs"], self.handoff["inputs"])
        self.assertEqual(result["requirements"], self.state["requirement_ledger"][:2])
        self.assertEqual(result["resource_retrieval_results"], self.state["resource_results"])
        self.assertEqual(result["task_context"]["relevant_artifacts"], self.state["artifacts"][:1])
        self.assertEqual(result["task_context"]["constraints"], self.state["constraints"])
        self.assertEqual(result["execution_flags"], self.state["execution_flags"])
        self.assertFalse(result["context_policy"]["host_release_verified"])
        self.assertNotIn("irrelevant history", json.dumps(result))
        self.assertNotIn("previous skill", json.dumps(result))
        self.assertEqual(original, self.state)

    def test_missing_and_conflicting_requirements_rejected(self):
        self.handoff["context_selection"]["requirement_ids"] = ["unknown"]
        with self.assertRaisesRegex(ValueError, "Unknown requirements"):
            context.prepare(self.state, self.handoff)
        self.handoff["context_selection"]["requirement_ids"] = ["api"]
        self.handoff["requirements"] = [{"id": "api", "requirement": "different API"}]
        with self.assertRaisesRegex(ValueError, "Conflicting requirement"):
            context.prepare(self.state, self.handoff)

    def test_layout_honors_task_paths_and_preserves_reference_fields(self):
        self.state["task_layout"] = {"scripts": "native/src", "predictions": "results/native"}
        self.state["active_step"] = {"step_id": "s2", "round_index": 2}
        self.handoff["context_selection"]["artifact_ids"].append("old_log")
        prepared = context.prepare(self.state, self.handoff)["step_handoff"]
        self.assertEqual(prepared["artifact_layout"]["scripts"], "native/src")
        self.assertEqual(prepared["artifact_layout"]["predictions"], "results/native")
        self.assertEqual(prepared["artifact_layout"]["training"], ".onescience/round_2/training")
        self.assertEqual(prepared["artifact_layout"]["inference"], ".onescience/round_2/inference")
        self.assertEqual(prepared["artifact_layout"]["paper2code_work"], ".onescience/paper2code_work")
        self.assertEqual(prepared["task_context"]["relevant_artifacts"], self.state["artifacts"])
        self.state.pop("active_step")
        fixed = context.prepare(self.state, self.handoff)["step_handoff"]
        self.assertEqual(fixed["artifact_layout"]["training"], ".onescience/training")

    def test_followup_projects_current_intent_and_negative_result_without_deciding_science(self):
        self.state["intent_profile"] = {"domain_hints": ["earth"], "intent_aspects": [
            {"aspect_key": "research_followup", "goal": "处理尚未满足的联合条件", "evidence": ["evaluation-2"]},
            {"aspect_key": "report_generation", "goal": "后续归档"}]}
        self.state["observations"] = [
            {"step_id": "old", "summary": "old result"},
            {"step_id": "evaluation-2", "status": "success", "checks": [
                {"criterion_ref": "hot", "state": "met"}, {"criterion_ref": "overall", "state": "violated"}]}]
        self.state["research_campaign"] = {"round_id": "r2", "selection_frozen": False,
                                            "protocol": {"protocol_id": "protocol-2"}}
        self.handoff["context_selection"].update(intent_aspect_keys=["research_followup"],
                                                 latest_observation=True, campaign_round=True)
        result = context.prepare(self.state, self.handoff)["step_handoff"]
        projected = result["task_context"]
        self.assertEqual(projected["current_intent"]["intent_aspects"], self.state["intent_profile"]["intent_aspects"][:1])
        self.assertEqual(projected["latest_observation"], self.state["observations"][-1])
        self.assertEqual(projected["current_round"]["round_id"], "r2")
        self.assertNotIn("old result", json.dumps(result))
        self.assertNotIn("report_generation", json.dumps(result))
        self.assertNotIn("decision", projected)
        self.assertEqual(result["execution_skill"], self.handoff["execution_skill"])
        self.handoff["task_context"] = {"latest_observation": self.state["observations"][0]}
        with self.assertRaisesRegex(ValueError, "stale latest_observation"):
            context.prepare(self.state, self.handoff)

    def test_analysis_receives_selected_evaluations_across_runs(self):
        baseline = {"artifact_id": "reference", "path": "dev/reference.json"}
        earlier = {"artifact_id": "first", "path": "dev/first.json", "sha256": "abc"}
        current = {"artifact_id": "next", "path": "dev/next.json", "sha256": "def"}
        unrelated = {"artifact_id": "other_branch", "path": "dev/other.json"}
        self.state["artifacts"] = [baseline, earlier, unrelated, current]
        self.state["observations"] = [{"step_id": "first"}, {"step_id": "next"}]

        prepared = context.prepare(self.state, {
            "step_id": "compare",
            "execution_skill": "onescience-experiment-analyzer",
            "step_goal": "比较历轮实验",
            "inputs": {"operation_type": "compare_experiment_results"},
            "context_selection": {
                "requirement_ids": ["api"],
                "artifact_ids": ["reference", "first", "next"],
                "latest_observation": True,
            },
        })["step_handoff"]

        self.assertEqual(prepared["task_context"]["relevant_artifacts"], [baseline, earlier, current])
        self.assertEqual(prepared["task_context"]["latest_observation"], {"step_id": "next"})
        self.assertNotIn("observations", prepared["task_context"])

    def test_execution_prohibition_cannot_be_raised_by_a_followup(self):
        self.state["execution_flags"]["execution_allowed"] = False
        self.handoff["execution_flags"] = {"execution_allowed": True}
        with self.assertRaisesRegex(ValueError, "execution prohibition"):
            context.prepare(self.state, self.handoff)

    def test_scoped_ledger_cannot_disappear_without_explicit_selection(self):
        del self.handoff["context_selection"]
        with self.assertRaisesRegex(ValueError, "Select requirement_ids"):
            context.prepare(self.state, self.handoff)

    def test_global_restrictions_and_task_identity(self):
        for field, value, message in [("task_id", "other", "different task"),
                                      ("output_root", "/other", "Conflicting output_root"),
                                      ("execution_flags", {"training_allowed": True}, "prohibition")]:
            with self.subTest(field=field):
                handoff = {**self.handoff, field: value}
                with self.assertRaisesRegex(ValueError, message):
                    context.prepare(self.state, handoff)
        self.state["resource_results"][0]["task_id"] = "other"
        with self.assertRaisesRegex(ValueError, "different task"):
            context.prepare(self.state, self.handoff)

    def test_delivery_scope_does_not_expand(self):
        self.handoff["completion_scope"] = "spec_delivery"
        self.assertEqual(context.prepare(self.state, self.handoff)["step_handoff"]["completion_scope"], "spec_delivery")
        self.state["completion_scope"] = "spec_delivery"
        for scope in ("code_delivery", "scientific_result"):
            self.handoff["completion_scope"] = scope
            with self.assertRaisesRegex(ValueError, "cannot expand"):
                context.prepare(self.state, self.handoff)

    def test_autonomy_and_selector_typo_cannot_change_task_scope(self):
        self.state["execution_flags"]["autonomous_mode"] = False
        self.handoff["execution_flags"] = {"autonomous_mode": True}
        with self.assertRaisesRegex(ValueError, "autonomous_mode restriction"):
            context.prepare(self.state, self.handoff)
        self.handoff.pop("execution_flags")
        self.handoff["context_selection"]["artifacts_ids"] = ["spec"]
        with self.assertRaisesRegex(ValueError, "Unknown context selectors"):
            context.prepare(self.state, self.handoff)

    def test_history_and_invalid_flags_rejected(self):
        for extra in ({"task_state": self.state}, {"execution_flags": {"training_allowed": "false"}}):
            with self.assertRaises(ValueError):
                context.prepare(self.state, {**self.handoff, **extra})

    def claim_validation(self, owner, specification):
        state = {"task_id": "claim-case", "user_goal": "验证对照", "completion_scope": "scientific_result",
                 "execution_flags": {"training_allowed": True},
                 "artifacts": [{"artifact_id": "baseline"}, {"artifact_id": "candidate"},
                               {"artifact_id": "other-split"}]}
        handoff = {"step_id": "validate", "attempt": 2, "execution_skill": owner, "step_goal": "执行冻结评测",
                   "context_selection": {"claim_validation_detail_id": "current-detail",
                                         "artifact_ids": ["baseline", "candidate"]}}
        state["active_step"] = {"step_id": "validate", "attempt": 2, "execution_skill": owner,
                                "status": "pending", "detail_bundle_id": "current-detail",
                                "claim_validation_stage_id": "validation-stage"}
        state["global_plan"] = [{"stage_id": "validation-stage", "execution_skill": owner, "status": "active",
                                 "detail_bundle_id": "current-detail"}]
        state["plan_detail_store"] = [{"detail_bundle_id": "current-detail", "stage_id": "validation-stage",
                                       "execution_skill": owner, "detail_bundle": {
                                           "bundle_kind": "validation_spec", "payload": specification}}]
        return state, handoff

    def test_plan_delivery_cannot_dispatch_claim_validation(self):
        state, handoff = self.claim_validation("onescience-experiment-evaluation", {"protocol_id": "frozen"})
        state["completion_scope"] = "spec_delivery"
        state["global_plan"] = []
        state["plan_detail_store"] = []
        state.pop("active_step")
        with self.assertRaisesRegex(ValueError, "delivery-only"):
            context.prepare(state, handoff)

    def test_shared_comparison_keeps_each_claim_rule_and_scoped_artifacts(self):
        claims = [{"comparison_id": "paired", "claim_id": "accuracy", "decision_rule": "compare relative L2"},
                  {"comparison_id": "paired", "claim_id": "physical", "decision_rule": "check enstrophy error"}]
        specification = {"protocol_id": "frozen", "claim_comparisons": claims}
        state, handoff = self.claim_validation("onescience-experiment-analyzer", specification)
        state["plan_detail_store"].append({"detail_bundle_id": "exploration-detail", "detail_bundle": {
            "bundle_kind": "validation_spec", "payload": {"protocol_id": "exploration"}}})
        result = context.prepare(state, handoff)["step_handoff"]
        self.assertEqual(result["inputs"]["validation_spec"], specification)
        self.assertEqual(result["task_context"]["relevant_artifacts"], state["artifacts"][:2])
        self.assertNotIn("exploration", json.dumps(result))

    def test_fixed_reevaluation_uses_existing_weights_without_training(self):
        specification = {"protocol_id": "frozen", "split_id": "confirmation", "evaluator_id": "same-scorer"}
        state, handoff = self.claim_validation("onescience-experiment-evaluation", specification)
        handoff["inputs"] = {"model_identity": {"artifact_id": "candidate"}}
        result = context.prepare(state, handoff)["step_handoff"]
        self.assertEqual(result["execution_skill"], "onescience-experiment-evaluation")
        self.assertFalse(result["execution_flags"]["training_allowed"])
        self.assertTrue(state["execution_flags"]["training_allowed"])
        self.assertEqual(result["inputs"], {**handoff["inputs"], "validation_spec": specification})

    def test_claim_validation_rejects_stale_stage_attempt_and_overrides(self):
        state, handoff = self.claim_validation("onescience-experiment-evaluation", {"protocol_id": "current"})
        with self.assertRaisesRegex(ValueError, "active step and attempt"):
            context.prepare(state, {**handoff, "attempt": 1})
        with self.assertRaisesRegex(ValueError, "active step and attempt"):
            context.prepare(state, {**handoff, "step_id": "another-step"})
        with self.assertRaisesRegex(ValueError, "validation_spec conflicts"):
            context.prepare(state, {**handoff, "inputs": {"validation_spec": {"protocol_id": "old"}}})
        state["global_plan"][0]["detail_bundle_id"] = "replacement-detail"
        with self.assertRaisesRegex(ValueError, "dispatchable plan stage"):
            context.prepare(state, handoff)
        state["global_plan"][0]["detail_bundle_id"] = "current-detail"
        state["global_plan"][0]["status"] = "skipped"
        with self.assertRaisesRegex(ValueError, "dispatchable plan stage"):
            context.prepare(state, handoff)

    def test_claim_validation_requires_the_active_stage_and_selector(self):
        state, handoff = self.claim_validation("onescience-experiment-evaluation", {"protocol_id": "current"})
        state["global_plan"].append({**state["global_plan"][0], "stage_id": "another-stage"})
        state["active_step"]["claim_validation_stage_id"] = "another-stage"
        with self.assertRaisesRegex(ValueError, "dispatchable plan stage"):
            context.prepare(state, handoff)
        handoff["context_selection"].pop("claim_validation_detail_id")
        with self.assertRaisesRegex(ValueError, "requires claim_validation_detail_id"):
            context.prepare(state, handoff)
        with self.assertRaisesRegex(ValueError, "requires claim_validation_detail_id"):
            context.prepare(state, {**handoff, "step_id": "another-step"})

    def test_claim_validation_requires_scoped_artifact_selection(self):
        state, handoff = self.claim_validation("onescience-experiment-evaluation", {"protocol_id": "current"})
        with self.assertRaisesRegex(ValueError, "selecting artifacts by artifact_ids"):
            context.prepare(state, {**handoff, "task_context": {"relevant_artifacts": [{"artifact_id": "other-split"}]}})
        handoff["context_selection"].pop("artifact_ids")
        with self.assertRaisesRegex(ValueError, "selecting artifacts by artifact_ids"):
            context.prepare(state, handoff)

    def test_claim_validation_rejects_unrelated_owners(self):
        for owner in ("onescience-trainer", "onescience-data-analyzer"):
            with self.subTest(owner=owner):
                state, handoff = self.claim_validation(owner, {"protocol_id": "current"})
                with self.assertRaisesRegex(ValueError, "requires an Experiment Analyzer or Experiment Evaluation owner"):
                    context.prepare(state, handoff)

    def test_analysis_waits_for_reevaluation_dependency(self):
        state, handoff = self.claim_validation("onescience-experiment-analyzer", {"protocol_id": "current"})
        state["global_plan"][0]["depends_on"] = ["reevaluate"]
        evaluation = {"stage_id": "reevaluate", "status": "active"}
        state["global_plan"].append(evaluation)
        with self.assertRaisesRegex(ValueError, "unfinished dependencies"):
            context.prepare(state, handoff)
        evaluation["status"] = "done"
        self.assertFalse(context.prepare(state, handoff)["step_handoff"]["execution_flags"]["training_allowed"])

    def test_cli_writes_full_context_but_returns_only_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            state, handoff, output = [root / name for name in ("state.json", "step.yaml", "context.json")]
            state.write_text(json.dumps(self.state))
            handoff.write_text(json.dumps(self.handoff))
            command = [sys.executable, str(SCRIPT), "--task-state", str(state), "--handoff", str(handoff)]
            completed = subprocess.run(command + ["--output", str(output)], capture_output=True, text=True)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            ref = json.loads(completed.stdout)
            self.assertEqual(ref["sha256"], hashlib.sha256(output.read_bytes()).hexdigest())
            self.assertEqual(ref["bytes"], output.stat().st_size)
            self.assertNotIn("step_handoff", ref)
            self.assertEqual(json.loads(output.read_text()), context.prepare(self.state, self.handoff))
            completed = subprocess.run(command + ["--output", str(state)], capture_output=True, text=True)
            self.assertNotEqual(completed.returncode, 0)
            self.assertEqual(json.loads(state.read_text()), self.state)


if __name__ == "__main__":
    unittest.main()

"""Exercise ledger transitions with metadata fixtures; never launch a job."""
import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import experiment_ledger as ledger
from experiment_admission import ledger_path, receipt, verify_submission
from job_lifecycle import Journal


class RoundLedgerTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / ".onescience").mkdir()
        (self.root / "run.json").write_text("{}")
        self.state = {"task_id": "round-case", "completion_scope": "scientific_result",
                      "execution_flags": {"training_allowed": True},
                      "research_campaign": {"protocol": {"protocol_id": "p0", "exploration_split": "dev0",
                                                           "confirmation_split": "test0"},
                                            "budget": {"unit": "wall-seconds", "cap": 600,
                                                       "confirmation_reserve": 60},
                                            "selection_frozen": False, "attempts": [],
                                            "trial_step_ids": ["baseline", "next", "probe"]}}
        self.candidate = {"step_id": "baseline", "trial_id": "baseline", "attempt": 1,
                          "stage": "exploration", "protocol_id": "p0", "split_id": "dev0",
                          "configuration_fingerprint": "a" * 64, "max_cost": 300,
                          "budget_unit": "wall-seconds"}
        self.persist()

    def persist(self):
        (self.root / ".onescience/task_state.json").write_text(json.dumps(self.state))

    def manifest(self, name, ids):
        path = self.root / (name + ".json")
        path.write_text(json.dumps({"dataset_id": "canonical-source-v1", "sample_ids": ids}))
        return {"path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}

    def parent(self, cost=240):
        admission = ledger.update(self.root, "reserve", self.candidate)
        self.old_receipt = copy.deepcopy(admission["campaign_admission"])
        journal = Journal(self.root, "round-case", "baseline", 1)
        journal.path.parent.mkdir(parents=True, exist_ok=True)
        journal.save({**journal.key, "owner": "onescience-trainer", "configuration_fingerprint": "a" * 64,
                      "budget": {"campaign": admission["campaign_budget"]},
                      "campaign_admission": admission["campaign_admission"],
                      "identity": {"job_id": "301"}, "execution_state": "failed",
                      "submission_state": "submitted", "campaign_actual_cost": cost,
                      "exit_code": 1, "status_source": "unit_fixture", "logs": {}, "artifacts": []})
        ledger.update(self.root, "settle", self.candidate)
        self.state["research_campaign"]["selection_frozen"] = True
        self.persist()
        ledger.update(self.root, "record_access", {"access_id": "dev0-read", "role": "development",
                                                  "manifest": self.manifest("dev0", ["input-a", "target-a"])})
        ledger.update(self.root, "record_access", {"access_id": "test0-read", "role": "confirmation",
                                                  "manifest": self.manifest("test0", ["input-b", "target-b"])})

    def plan(self, ids=None):
        spec = {"round_id": "r1", "parent_round_id": "initial",
                "protocol": {"protocol_id": "p1", "exploration_split": "dev1", "confirmation_split": "test1"},
                "confirmation_reserve": 60, "minimum_trial_cost": 60,
                "confirmation_manifest": self.manifest("test1", ids or ["input-c", "target-c"])}
        self.state["research_campaign"]["next_round"] = spec
        self.persist()
        return spec

    def activate(self, spec):
        result = ledger.update(self.root, "open_round", spec)
        self.assertEqual(result["action"], "opened")
        self.state["research_campaign"].update(result["campaign_projection"])
        self.state["research_campaign"].pop("next_round")
        self.persist()
        return result

    def next_candidate(self):
        return {**self.candidate, "step_id": "next", "trial_id": "next", "round_id": "r1",
                "protocol_id": "p1", "split_id": "dev1", "configuration_fingerprint": "b" * 64,
                "max_cost": 180}

    def test_successor_keeps_parent_cost_protocol_and_legacy_receipt(self):
        self.parent()
        spec = self.plan()
        opened = self.activate(spec)
        snapshot = ledger.update(self.root, "snapshot", {})
        self.assertEqual((snapshot["charged_cost"], snapshot["remaining"]), (240, 360))
        self.assertTrue(snapshot["rounds"][0]["selection_frozen"])
        self.assertEqual(snapshot["rounds"][0]["protocol"]["protocol_id"], "p0")
        self.assertEqual(receipt("round-case", snapshot["attempts"][0]), self.old_receipt)
        self.assertEqual(ledger.update(self.root, "open_round", spec)["action"], "reuse")
        self.assertEqual(opened["campaign_projection"]["protocol"]["protocol_id"], "p1")
        admission = ledger.update(self.root, "reserve", self.next_candidate())
        self.assertEqual(admission["action"], "reserve")
        self.assertEqual(admission["campaign_admission"]["round_id"], "r1")
        self.assertEqual(ledger.update(self.root, "reserve", self.next_candidate())["action"], "resume_reserved")
        self.assertEqual(ledger.update(self.root, "snapshot", {})["charged_cost"], 420)
        oversized = {**self.next_candidate(), "trial_id": "oversized", "step_id": "oversized", "max_cost": 300}
        self.assertEqual(ledger.update(self.root, "reserve", oversized)["reason"], "insufficient_budget")

    def test_large_trial_uses_planned_effective_cost_and_preserves_confirmation(self):
        minimum_cost = 40_000 // 2 + 600
        self.state["intent_profile"] = {"training_mode": "bounded_development"}
        campaign = self.state["research_campaign"]
        campaign["budget"] = {"unit": "wall-seconds", "cap": minimum_cost + 6_000,
                              "confirmation_reserve": 6_000}
        contract = self.root / "development-contract.json"
        protocol = self.root / "protocol.json"
        protocol.write_text(json.dumps(campaign["protocol"]))
        contract.write_text(json.dumps({"task_id": self.state["task_id"],
                                       "protocol_id": campaign["protocol"]["protocol_id"],
                                       "protocol": {"path": protocol.name,
                                                    "sha256": hashlib.sha256(protocol.read_bytes()).hexdigest()},
                                       "development_criteria": ["accuracy"], "confirmation_criteria": ["accuracy"]}))
        campaign["development_contract"] = {"path": contract.name,
                                             "sha256": hashlib.sha256(contract.read_bytes()).hexdigest()}
        self.persist()
        self.assertEqual(ledger.update(self.root, "reserve", self.candidate)["reason"],
                         "missing_minimum_trial_cost")
        campaign["trial_minimum_costs"] = {"baseline": minimum_cost}
        self.persist()
        result = ledger.update(self.root, "reserve", {**self.candidate, "max_cost": 360})
        self.assertEqual(result["reason"], "below_minimum_trial_cost")
        self.assertEqual(result["minimum_trial_cost"], minimum_cost)
        self.assertEqual(ledger.update(self.root, "snapshot", {})["attempts"], [])
        result = ledger.update(self.root, "reserve", {**self.candidate, "max_cost": minimum_cost + 60})
        self.assertEqual(result["reason"], "insufficient_budget")
        approved = {**self.candidate, "max_cost": minimum_cost}
        self.assertEqual(ledger.update(self.root, "reserve", approved)["action"], "reserve")
        self.assertEqual(ledger.update(self.root, "snapshot", {})["remaining"], 6_000)

    def test_open_round_requires_effective_cost_from_resource_plan(self):
        self.parent()
        spec = self.plan()
        del spec["minimum_trial_cost"]
        self.persist()
        self.assertEqual(ledger.update(self.root, "open_round", spec)["reason"],
                         "missing_minimum_trial_cost")

    def test_open_round_recovery_before_task_projection_is_idempotent(self):
        self.parent()
        spec = self.plan()
        first = ledger.update(self.root, "open_round", spec)
        self.assertEqual(ledger.update(self.root, "open_round", spec)["campaign_projection"], first["campaign_projection"])
        with self.assertRaisesRegex(ValueError, "active protocol"):
            ledger.update(self.root, "snapshot", {})

    def test_protocol_labels_cannot_hide_observation_overlap(self):
        for sample in ["target-b", "input-b", "target-a", "input-a"]:
            with self.subTest(sample=sample):
                if not hasattr(self, "old_receipt"):
                    self.parent()
                spec = self.plan([sample])
                self.assertEqual(ledger.update(self.root, "open_round", spec)["reason"],
                                 "confirmation_evidence_already_used")

    def test_fresh_confirmation_cannot_overlap_planned_development(self):
        self.parent()
        spec = self.plan()
        spec["development_manifest"] = self.manifest("dev1", ["input-c"])
        self.state["research_campaign"]["next_round"] = spec
        self.persist()
        self.assertEqual(ledger.update(self.root, "open_round", spec)["reason"],
                         "confirmation_overlaps_development")

    def test_exposure_cannot_be_hidden_by_a_failed_operation(self):
        self.parent()
        self.activate(self.plan())
        result = ledger.update(self.root, "record_access", {"access_id": "leak", "role": "development",
                                                            "manifest": self.manifest("leak", ["target-c"])})
        self.assertEqual(result["reason"], "confirmation_evidence_exposed")
        snapshot = ledger.update(self.root, "snapshot", {})
        self.assertIn("leak", [entry["access_id"] for entry in snapshot["evidence_accesses"]])
        self.assertEqual(ledger.update(self.root, "reserve", self.next_candidate())["reason"],
                         "confirmation_evidence_exposed")

    def test_inflight_cost_cannot_be_reset_by_a_new_round(self):
        ledger.update(self.root, "reserve", self.candidate)
        self.state["research_campaign"]["selection_frozen"] = True
        self.persist()
        self.assertEqual(ledger.update(self.root, "open_round", self.plan())["reason"], "await_parent_settlement")

    def test_legacy_unknown_confirmation_history_is_not_assumed_independent(self):
        self.state["research_campaign"]["selection_frozen"] = True
        self.persist()
        self.assertEqual(ledger.update(self.root, "open_round", self.plan())["reason"],
                         "parent_confirmation_history_missing")

    def test_budget_cannot_change_and_reuse_cannot_change_a_round(self):
        self.parent()
        spec = self.plan()
        self.activate(spec)
        with self.assertRaisesRegex(ValueError, "different protocol"):
            ledger.update(self.root, "open_round", {**spec, "confirmation_reserve": 0})
        self.state["research_campaign"]["budget"]["cap"] += 1
        self.persist()
        with self.assertRaisesRegex(ValueError, "parent task or budget"):
            ledger.update(self.root, "open_round", spec)

    def test_round_activation_requires_planned_binding_and_budget(self):
        self.parent(cost=550)
        spec = self.plan()
        self.assertEqual(ledger.update(self.root, "open_round", spec)["reason"], "insufficient_budget")
        with self.assertRaisesRegex(ValueError, "planned Task State"):
            ledger.update(self.root, "open_round", {**spec, "minimum_trial_cost": 61})

    def test_manifest_hash_and_source_identity_are_verified(self):
        self.parent()
        spec = self.plan()
        (self.root / spec["confirmation_manifest"]["path"]).write_text("{}")
        with self.assertRaisesRegex(ValueError, "fingerprint"):
            ledger.update(self.root, "open_round", spec)

    def test_access_identity_cannot_be_rebound(self):
        self.parent()
        self.assertEqual(ledger.update(self.root, "record_access", {
            "access_id": "test0-read", "role": "confirmation", "manifest": self.manifest("test0", ["input-b", "target-b"])
        })["action"], "recorded")
        with self.assertRaisesRegex(ValueError, "reused for different data"):
            ledger.update(self.root, "record_access", {"access_id": "test0-read", "role": "confirmation",
                                                       "manifest": self.manifest("other", ["different"] )})

    def test_frozen_round_cannot_be_reopened(self):
        self.parent()
        self.state["research_campaign"]["selection_frozen"] = False
        self.persist()
        with self.assertRaisesRegex(ValueError, "cannot reopen"):
            ledger.update(self.root, "snapshot", {})

    def test_inspection_cost_is_bound_to_runtime_owner_without_training_permission(self):
        self.state["execution_flags"] = {"training_allowed": False, "execution_allowed": True}
        self.persist()
        probe = {**self.candidate, "trial_id": "probe", "step_id": "probe", "owner": "onescience-runtime", "max_cost": 60}
        admission = ledger.update(self.root, "reserve", probe)
        self.assertEqual(admission["action"], "reserve")
        spec = {"channel": "local_slurm", "owner": "onescience-runtime", "local_work_dir": ".",
                "target": {"script": "probe.sh"}, "budget": {"campaign": admission["campaign_budget"]},
                "configuration_fingerprint": "a" * 64, "campaign_admission": admission["campaign_admission"]}
        journal = Journal(self.root, "round-case", "probe", 1)
        with journal.lock(create=True):
            job = journal.new(spec)
        self.assertEqual(verify_submission(self.root, job), 60)
        self.assertEqual(ledger.update(self.root, "reserve", self.candidate)["action"], "plan_only")
        with self.assertRaisesRegex(ValueError, "owner differs"):
            verify_submission(self.root, {**job, "owner": "onescience-infer"})
        self.state["execution_flags"]["execution_allowed"] = False
        self.persist()
        with self.assertRaisesRegex(ValueError, "not authorized"):
            verify_submission(self.root, job)

    def test_legacy_receipt_does_not_gain_optional_round_fields(self):
        admission = ledger.update(self.root, "reserve", self.candidate)
        self.assertNotIn("round_id", admission["campaign_admission"])
        self.assertNotIn("owner", admission["campaign_admission"])

    def test_execution_prohibition_also_covers_an_ordinary_unbound_check(self):
        self.state["execution_flags"]["execution_allowed"] = False
        self.persist()
        journal = Journal(self.root, "round-case", "ordinary-check", 1)
        with journal.lock(create=True):
            job = journal.new({"channel": "local_direct", "owner": "onescience-runtime",
                               "local_work_dir": ".", "target": {"script": "check.sh"}})
        with self.assertRaisesRegex(ValueError, "execution is not authorized"):
            verify_submission(self.root, job)

    def test_missing_successor_evidence_cannot_be_replaced_by_a_label(self):
        self.parent()
        spec = self.plan()
        spec.pop("confirmation_manifest")
        self.state["research_campaign"]["next_round"] = spec
        self.persist()
        self.assertEqual(ledger.update(self.root, "open_round", spec)["reason"], "independent_evidence_unavailable")


if __name__ == "__main__":
    unittest.main()

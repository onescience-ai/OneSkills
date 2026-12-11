"""Exercise the command used to consume professional criterion states."""

import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/check_professional_feedback.py"


def digest_json(value):
    return hashlib.sha256(json.dumps(value).encode()).hexdigest()


class ProfessionalFeedbackTest(unittest.TestCase):
    def run_check(self, refs, evaluation=None, digest=None, pre_freeze=False, proposal=None,
                  options=(), diagnostic=None):
        with tempfile.TemporaryDirectory() as directory:
            command = [sys.executable, "-B", str(SCRIPT)]
            for ref in refs:
                command.extend(["--criterion-ref", ref])
            if evaluation is not None:
                path = Path(directory) / "assessment.json"
                content = json.dumps(evaluation).encode()
                path.write_bytes(content)
                command.extend(["--evaluation", str(path), "--sha256",
                                digest or hashlib.sha256(content).hexdigest()])
            if pre_freeze:
                command.append("--pre-freeze")
            if proposal is not None:
                path = Path(directory) / "proposal.json"
                content = json.dumps(proposal).encode()
                path.write_bytes(content)
                command.extend(["--development-proposal", str(path), "--proposal-sha256",
                                hashlib.sha256(content).hexdigest()])
            if diagnostic is not None:
                path = Path(directory) / "diagnostic.json"
                path.write_text(json.dumps(diagnostic))
                command.extend(["--development-diagnostic", str(path),
                                "--diagnostic-sha256", digest_json(diagnostic)])
            command.extend(options)
            return subprocess.run(command, capture_output=True, text=True, check=False)

    def assert_projection(self, refs, checks, expected):
        result = self.run_check(refs, {"checks": checks, "metrics": [{"value": 0}]})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), expected)

    def test_one_failed_guard_keeps_required_group_pending(self):
        for improvement, guard in (("hot24", "overall24"), ("target_A", "guard_B")):
            self.assert_projection(
                [improvement, guard],
                [{"criterion_ref": improvement, "state": "met"},
                 {"criterion_ref": guard, "state": "violated"}],
                {"all_required_met": False,
                 "pending": [{"criterion_ref": guard, "state": "violated"}]},
            )

    def test_all_required_checks_met(self):
        self.assert_projection(
            ["required"],
            [{"criterion_ref": "required", "state": "met"},
             {"criterion_ref": "optional", "state": "violated"}],
            {"all_required_met": True, "pending": []},
        )

    def test_unknown_missing_and_inapplicable_are_distinct(self):
        self.assert_projection(
            ["a", "b", "c"],
            [{"criterion_ref": "a", "state": "unknown"},
             {"criterion_ref": "b", "state": "not_applicable"}],
            {"all_required_met": False, "pending": [
                {"criterion_ref": "a", "state": "unknown"},
                {"criterion_ref": "b", "state": "not_applicable"},
                {"criterion_ref": "c", "state": "missing"},
            ]},
        )

    def test_absent_receipt_keeps_requirement_pending(self):
        result = self.run_check(["a"])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "all_required_met": False, "pending": [{"criterion_ref": "a", "state": "missing"}],
        })

    def test_invalid_or_duplicate_observations_are_rejected(self):
        met = {"criterion_ref": "a", "state": "met"}
        for checks in (None, [met, met], [{"criterion_ref": "a", "state": "pass"}]):
            result = self.run_check(["a"], {"checks": checks})
            self.assertEqual(result.returncode, 2)
            self.assertEqual(result.stdout, "")

    def test_changed_artifact_is_rejected(self):
        result = self.run_check(["a"], {"checks": []}, digest="0" * 64)
        self.assertEqual(result.returncode, 2)
        self.assertIn("SHA-256", result.stderr)

    def test_failed_development_requires_expert_and_can_continue_or_freeze_fallback(self):
        evaluation = {
            "spec_refs": {"data_role": "development"},
            "checks": [{"criterion_ref": "improvement", "state": "violated"}],
        }
        digest = hashlib.sha256(json.dumps(evaluation).encode()).hexdigest()
        cases = [
            (None, "expert_review_required"),
            (("deepen", "continue_development", "Test a larger correction cap.",
              [{"action": "execute_experiment_trial"}]), "continue_development"),
            (("stop", "freeze_fallback", "Remaining budget only covers confirmation.", []),
             "freeze_fallback"),
        ]
        for case, expected in cases:
            with self.subTest(expected=expected):
                proposal = None
                if case:
                    direction, action, reason, steps = case
                    proposal = {"planner_proposal": {
                        "planner_id": "onescience-experiment-optimization",
                        "plan_fragment": steps,
                        "planning_details": {"direction_decision": {
                            "decision": direction,
                            "pre_freeze": {"action": action, "reason": reason, "evaluation_sha256": digest},
                        }},
                    }}
                result = self.run_check(["improvement"], evaluation, pre_freeze=True, proposal=proposal)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout), {
                    "all_required_met": False,
                    "pending": [{"criterion_ref": "improvement", "state": "violated"}],
                    "pre_freeze_action": expected,
                })

    def test_freeze_review_requires_current_development_evidence(self):
        evaluation = {
            "spec_refs": {"data_role": "development"},
            "checks": [{"criterion_ref": "improvement", "state": "met"}],
        }
        missing = self.run_check(["improvement"], pre_freeze=True)
        self.assertEqual(missing.returncode, 0, missing.stderr)
        self.assertEqual(json.loads(missing.stdout)["pre_freeze_action"], "await_development_evaluation")
        passed = self.run_check(["improvement"], evaluation, pre_freeze=True)
        self.assertEqual(passed.returncode, 0, passed.stderr)
        self.assertEqual(json.loads(passed.stdout)["pre_freeze_action"], "freeze_eligible")
        confirmation = {**evaluation, "spec_refs": {"data_role": "confirmation"}}
        rejected = self.run_check(["improvement"], confirmation, pre_freeze=True)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("development data role", rejected.stderr)

    def test_stale_or_unexplained_fallback_is_rejected(self):
        evaluation = {
            "spec_refs": {"data_role": "development"},
            "checks": [{"criterion_ref": "improvement", "state": "violated"}],
        }
        digest = hashlib.sha256(json.dumps(evaluation).encode()).hexdigest()
        for bound, reason, message in [
            ("0" * 64, "The search is complete.", "current development evaluation"),
            (digest, "", "must explain"),
        ]:
            with self.subTest(message=message):
                proposal = {
                    "planner_id": "onescience-experiment-optimization",
                    "planning_details": {"direction_decision": {"decision": "stop", "pre_freeze": {
                        "action": "freeze_fallback", "reason": reason, "evaluation_sha256": bound,
                    }}},
                }
                result = self.run_check(["improvement"], evaluation, pre_freeze=True, proposal=proposal)
                self.assertEqual(result.returncode, 2)
                self.assertIn(message, result.stderr)

    def test_required_review_binds_evaluation_models_and_diagnostic_before_promotion(self):
        candidate, reference = "a" * 64, "b" * 64
        options = ["--require-development-review", "--candidate-sha256", candidate,
                   "--reference-sha256", reference]
        evaluation = {
            "spec_refs": {"data_role": "development",
                          "model": {"sha256": candidate}, "reference": {"sha256": reference}},
            "checks": [{"criterion_ref": "gain", "state": "met"},
                       {"criterion_ref": "guard", "state": "met"}],
        }
        diagnostic = {"evaluation": {"sha256": digest_json(evaluation)}, "diagnostics": [
            {"diagnostic_id": "effect-by-independent-group"}
        ]}
        review = {
            "action": "approve_candidate", "reason": "Paired effects cover the groups in the protocol.",
            "evaluation_sha256": digest_json(evaluation),
        }
        proposal = {"planner_proposal": {
            "planner_id": "onescience-experiment-optimization",
            "planning_details": {"direction_decision": {"decision": "promote", "pre_freeze": review}},
        }}
        refs = ["gain", "guard"]
        waiting = self.run_check(refs, evaluation, pre_freeze=True, options=options)
        self.assertEqual(waiting.returncode, 0, waiting.stderr)
        self.assertTrue(json.loads(waiting.stdout)["all_required_met"])
        self.assertEqual(json.loads(waiting.stdout)["pre_freeze_action"], "expert_review_required")

        missing = self.run_check(refs, evaluation, pre_freeze=True, options=options, proposal=proposal)
        self.assertEqual(missing.returncode, 2)
        self.assertIn("requires a bound development diagnosis", missing.stderr)

        review["diagnostic_sha256"] = digest_json(diagnostic)
        approved = self.run_check(refs, evaluation, pre_freeze=True, options=options,
                                  proposal=proposal, diagnostic=diagnostic)
        self.assertEqual(approved.returncode, 0, approved.stderr)
        self.assertEqual(json.loads(approved.stdout)["pre_freeze_action"], "freeze_eligible")

        for stale_options, message in (
            ([*options[:-1], "c" * 64], "expected reference"),
            ([*options[:2], "c" * 64, *options[3:]], "expected model"),
        ):
            result = self.run_check(refs, evaluation, pre_freeze=True, options=stale_options,
                                    proposal=proposal, diagnostic=diagnostic)
            self.assertEqual(result.returncode, 2)
            self.assertIn(message, result.stderr)

        stale = {**diagnostic, "evaluation": {"sha256": "c" * 64}}
        result = self.run_check(refs, evaluation, pre_freeze=True, options=options,
                                proposal=proposal, diagnostic=stale)
        self.assertEqual(result.returncode, 2)
        self.assertIn("diagnosis does not bind the current development evaluation", result.stderr)

        changed = {**diagnostic, "diagnostics": []}
        result = self.run_check(refs, evaluation, pre_freeze=True, options=options,
                                proposal=proposal, diagnostic=changed)
        self.assertEqual(result.returncode, 2)
        self.assertIn("proposal does not bind the supplied development diagnosis", result.stderr)

        evaluation["checks"][-1]["state"] = "unknown"
        review["evaluation_sha256"] = digest_json(evaluation)
        diagnostic["evaluation"]["sha256"] = review["evaluation_sha256"]
        review["diagnostic_sha256"] = digest_json(diagnostic)
        result = self.run_check(refs, evaluation, pre_freeze=True, options=options,
                                proposal=proposal, diagnostic=diagnostic)
        self.assertEqual(result.returncode, 2)
        self.assertIn("requires all declared development checks to be met", result.stderr)

    def test_required_review_cannot_freeze_fallback_without_diagnosis(self):
        candidate, reference = "a" * 64, "b" * 64
        options = ["--require-development-review", "--candidate-sha256", candidate,
                   "--reference-sha256", reference]
        evaluation = {
            "spec_refs": {"data_role": "development",
                          "model": {"sha256": candidate}, "reference": {"sha256": reference}},
            "checks": [{"criterion_ref": "guard", "state": "violated"}],
        }
        review = {"action": "freeze_fallback", "reason": "The candidate violated the guard.",
                  "evaluation_sha256": digest_json(evaluation)}
        proposal = {"planner_id": "onescience-experiment-optimization", "planning_details": {
            "direction_decision": {"decision": "stop", "pre_freeze": review},
        }}
        rejected = self.run_check(["guard"], evaluation, pre_freeze=True, options=options, proposal=proposal)
        self.assertEqual(rejected.returncode, 2)
        self.assertIn("fallback freeze requires a bound development diagnosis", rejected.stderr)

        diagnostic = {"evaluation": {"sha256": review["evaluation_sha256"]}}
        review["diagnostic_sha256"] = digest_json(diagnostic)
        accepted = self.run_check(["guard"], evaluation, pre_freeze=True, options=options,
                                  proposal=proposal, diagnostic=diagnostic)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.assertEqual(json.loads(accepted.stdout)["pre_freeze_action"], "freeze_fallback")


if __name__ == "__main__":
    unittest.main()

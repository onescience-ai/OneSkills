"""Exercise shared route checks and the actual online CLI without networking."""
import contextlib
from datetime import datetime, timezone
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
SKILLS = SCRIPTS.parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = load("knowledge_fallback_gate")
modelscope = load("modelscope_knowledge")


class KnowledgeFallbackTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.record = {
            "ts": datetime.now(timezone.utc).isoformat(), "session_id": "session", "retrieval_id": "recall",
            "knowledge_gap": True,
            "knowledge_requests": [{"id": "usage", "kind": "model", "entity": "ShockCast", "question": "Training usage"}],
            "remaining_gaps": ["usage"], "fallback_resolution": "unresolved", "online_fallback": "modelscope",
            "repository_receipts": [], "online_receipts": [], "coverage": {},
        }
        self.file = self.root / ".onescience/gaps.jsonl"
        self.payload = {"root": str(self.root), "phase": "online", "session_id": "session",
                        "retrieval_id": "recall", "record": self.record}
        self.save()

    def save(self):
        self.file.parent.mkdir(exist_ok=True)
        with self.file.open("a") as stream:
            stream.write(json.dumps(self.record) + "\n")

    def failed_modelscope(self):
        with patch.object(modelscope, "get_json", side_effect=modelscope.KnowledgeError("unavailable", "network_error")):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                status = modelscope.main(["search", "--repo-type", "model", "--query", "ShockCast",
                                         "--request-id", "recall", "--session-id", "session", "--gap-id", "usage",
                                         "--output-dir", str(self.root / "modelscope")])
        self.assertEqual(status, 0)
        receipt = json.loads(output.getvalue())
        self.record["repository_receipts"].append(receipt["receipt_path"])
        self.save()
        return receipt

    def command(self, script="param_lookup.py", extras=None):
        args = {"param_lookup.py": ["--software", "UnsupportedSoftware", "--calc", "unsupported", "--live"],
                "lit_search.py": ["ShockCast"], "structure_fetch.py": ["--formula", "H2O"]}[script]
        return [sys.executable, str(SKILLS / "onescience-online-knowledge/scripts" / script)] + args + [
            "--gate-context", str(self.file), "--session-id", "session", "--request-id", "recall",
            "--gap-id", "usage", "--workdir", str(self.root / "online")] + (extras or [])

    def test_actual_online_clis_reject_missing_modelscope_before_network_or_writes(self):
        for name in ("lit_search.py", "structure_fetch.py", "param_lookup.py"):
            with self.subTest(script=name):
                process = subprocess.run(self.command(name), capture_output=True, text=True, timeout=10)
                self.assertEqual(process.returncode, 2)
                self.assertIn("MODELSCOPE_FIRST_REQUIRED", process.stderr)
                self.assertFalse((self.root / "online").exists())

    def test_standalone_lookup_does_not_consume_unrelated_gap_files(self):
        process = subprocess.run([sys.executable,
            str(SKILLS / "onescience-online-knowledge/scripts/param_lookup.py"),
            "--software", "UnsupportedSoftware", "--calc", "unsupported", "--workdir", str(self.root / "standalone")],
            cwd=self.root, capture_output=True, text=True, timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr)
        self.assertTrue((self.root / "standalone/param_result.json").is_file())
        self.assertNotIn("onescience_receipt", process.stdout)

    def test_real_failure_receipt_allows_cli_and_generates_verifiable_online_receipt(self):
        self.failed_modelscope()
        self.assertTrue(gate.check(self.payload)["ok"])
        process = subprocess.run(self.command(), capture_output=True, text=True, timeout=10)
        self.assertEqual(process.returncode, 0, process.stderr)
        marker = json.loads(process.stdout.splitlines()[-1])
        file = Path(marker["onescience_receipt"])
        receipt = json.loads(file.read_text())
        self.assertEqual(receipt["status"], "not_found")
        self.assertEqual(receipt["session_id"], "session")
        self.assertEqual(receipt["knowledge_ids"], ["usage"])
        self.assertEqual(hashlib.sha256(Path(receipt["result_path"]).read_bytes()).hexdigest(), receipt["result_sha256"])
        self.record.update(online_receipts=[str(file)], online_fallback="modelscope_then_online_knowledge",
                           degraded_execution=True, degradation_note="Inspect only; no unsupported scientific conclusion.")
        self.assertTrue(gate.check(dict(self.payload, phase="execute"))["ok"])

    def test_online_cli_rejects_gap_scope_and_outside_task_paths(self):
        self.failed_modelscope()
        for extras, code in ((["--gap-id", "not-a-gap"], "GAP_SCOPE_MISMATCH"),
                             (["--workdir", str(self.root.parent / "outside")], "EVIDENCE_OUTSIDE_TASK")):
            process = subprocess.run(self.command(extras=extras), capture_output=True, text=True, timeout=10)
            self.assertEqual(process.returncode, 2)
            self.assertIn(code, process.stderr)

    def test_only_observed_unmodified_receipts_satisfy_host_checks(self):
        receipt = self.failed_modelscope()
        with self.assertRaisesRegex(gate.GateError, "宿主实际观察"):
            gate.check(dict(self.payload, observed_receipts={}))
        file = Path(receipt["receipt_path"])
        observed = {str(file): hashlib.sha256(file.read_bytes()).hexdigest()}
        self.assertTrue(gate.check(dict(self.payload, observed_receipts=observed))["ok"])
        file.write_text(file.read_text() + " ")
        with self.assertRaises(gate.GateError):
            gate.check(dict(self.payload, observed_receipts=observed))

    def test_latest_record_ignores_other_sessions_and_old_recalls(self):
        with self.file.open("a") as stream:
            stream.write(json.dumps(dict(self.record, session_id="foreign", knowledge_gap=False)) + "\n")
            stream.write(json.dumps(dict(self.record, retrieval_id="old", knowledge_gap=False)) + "\n")
        self.assertEqual(gate.latest_record(self.file, "session", "recall"), self.record)
        self.assertIsNone(gate.latest_record(self.file, "absent", "recall"))

    def test_science_branch_needs_no_repository_but_model_classification_cannot_change(self):
        self.record["knowledge_requests"][0]["kind"] = "science"
        self.record["online_fallback"] = "online_knowledge"
        self.assertTrue(gate.check(self.payload)["ok"])
        with self.assertRaises(gate.GateError):
            gate.check(dict(self.payload, requests_fingerprint=[["usage", "model", "ShockCast", "Training usage"]]))

    def test_resolved_requires_actual_content_coverage(self):
        self.failed_modelscope()
        self.record.update(remaining_gaps=[], fallback_resolution="resolved")
        with self.assertRaises(gate.GateError) as caught:
            gate.check(dict(self.payload, phase="execute"))
        self.assertEqual(caught.exception.code, "COVERAGE_EVIDENCE_REQUIRED")

    def test_multiline_abstract_and_fulltext_coverage_preserve_source_integrity(self):
        self.record["knowledge_requests"][0]["kind"] = "science"
        self.record.update(online_fallback="online_knowledge", remaining_gaps=[], fallback_resolution="resolved")
        fulltext = self.root / "paper.txt"
        fulltext.write_text("Training details\nThe validated configuration uses eight samples.\n", encoding="utf-8")
        abstract = "First line\nSecond line"
        result_file = self.root / "lit_result.json"
        result_file.write_text(json.dumps({"items": [{"verified_online": True, "source_type": "literature",
            "value": {"abstract": abstract, "fulltext_path": str(fulltext)}}]}), encoding="utf-8")
        receipt_file = self.root / "retrieval_receipt.json"
        receipt = {
            "producer": "onescience-online-knowledge/lit_search.py", "session_id": "session", "request_id": "recall",
            "retrieved_at": datetime.now(timezone.utc).isoformat(), "knowledge_ids": ["usage"], "status": "found",
            "result_path": str(result_file), "result_sha256": hashlib.sha256(result_file.read_bytes()).hexdigest(),
            "supporting_files": {str(fulltext): hashlib.sha256(fulltext.read_bytes()).hexdigest()},
        }
        receipt_file.write_text(json.dumps(receipt), encoding="utf-8")
        self.record["online_receipts"] = [str(receipt_file)]
        for excerpt in (abstract, "The validated configuration uses eight samples."):
            self.record["coverage"] = {"usage": {"receipt_path": str(receipt_file), "excerpt": excerpt}}
            self.assertTrue(gate.check(dict(self.payload, phase="execute"))["ok"])
        fulltext.write_text("changed", encoding="utf-8")
        with self.assertRaises(gate.GateError) as caught:
            gate.check(dict(self.payload, phase="execute"))
        self.assertEqual(caught.exception.code, "INVALID_ONLINE_RECEIPT")


if __name__ == "__main__":
    unittest.main()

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
sys.path.insert(0, str(SCRIPTS))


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
        self.record["root"] = str(self.root)
        self.payload = {"root": str(self.root), "phase": "online", "session_id": "session",
                        "retrieval_id": "recall", "record": self.record}


    def failed_modelscope(self):
        with patch.object(modelscope, "get_json", side_effect=modelscope.KnowledgeError("unavailable", "network_error")):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                status = modelscope.main(["search", "--repo-type", "model", "--query", "ShockCast",
                                         "--request-id", "recall", "--session-id", "session", "--gap-id", "usage",
                                         "--output-dir", str(self.root / "modelscope")])
        self.assertEqual(status, 0)
        receipt = json.loads(output.getvalue())
        self.record["repository_receipts"].append(receipt["receipt_path"])
        return receipt

    def command(self, script="param_lookup.py", extras=None):
        args = {"param_lookup.py": ["--software", "UnsupportedSoftware", "--calc", "unsupported", "--live"],
                "lit_search.py": ["ShockCast"], "structure_fetch.py": ["--formula", "H2O"]}[script]
        return [sys.executable, str(SKILLS / "onescience-online-knowledge/scripts" / script)] + args + [
            "--knowledge-context", json.dumps(self.record),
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
        self.assertTrue(gate.check(dict(self.payload, phase="finish"))["ok"])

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

    def test_local_coverage_performs_no_remote_calls(self):
        payload = dict(self.payload, record=dict(self.record, knowledge_gap=False, remaining_gaps=[]))
        with patch.object(modelscope, "get_json") as provider:
            self.assertEqual(modelscope.run_recall(payload)["next_action"], "return_local")
        provider.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_mrms_miss_calls_dataset_search_and_advances_to_online(self):
        self.record["knowledge_requests"] = [
            {"id": "usage", "kind": "dataset", "entity": "MRMS", "question": "MRMS fields"}
        ]
        with patch.object(modelscope, "get_json", return_value={"data": {"datasets": [], "total_count": 0}}) as provider:
            result = modelscope.run_recall(self.payload)
        provider.assert_called_once()
        self.assertIn("/datasets?", provider.call_args.args[0])
        receipt_path = Path(result["context"]["repository_receipts"][0])
        self.assertEqual(json.loads(receipt_path.read_text())["status"], "not_found")
        payload = dict(self.payload, record=result["context"])
        self.assertTrue(gate.check(payload)["ok"])
        with self.assertRaisesRegex(gate.GateError, "请在线"):
            gate.check(dict(payload, phase="finish"))

    def test_science_requires_both_modelscope_repository_types(self):
        self.record["knowledge_requests"][0]["kind"] = "science"

        def empty_search(url, _timeout):
            collection = url.split("?")[0].strip("/")
            return {"data": {collection: [], "total_count": 0}}

        with patch.object(modelscope, "get_json", side_effect=empty_search) as provider:
            result = modelscope.run_recall(self.payload)
        self.assertEqual(provider.call_count, 2)
        self.assertTrue(gate.check(dict(self.payload, record=result["context"]))["ok"])

    def test_continue_runs_only_uncovered_items_and_reuses_existing_attempt(self):
        self.record["knowledge_requests"] = [
            {"id": "usage", "kind": "model", "entity": "ShockCast", "question": "Training usage"},
            {"id": "settings", "kind": "science", "entity": "UnsupportedSoftware",
             "question": "Settings", "online_channel": "parameter", "calculation": "unsupported"},
        ]
        self.record["remaining_gaps"] = ["usage", "settings"]
        listing = {"data": {"models": [{"id": "OneScience/ShockCast"}], "total_count": 1}}
        readme = {"data": {"id": "OneScience/ShockCast", "owner": "OneScience", "readme": "Training usage: run train."}}
        empty_datasets = {"data": {"datasets": [], "total_count": 0}}
        empty_models = {"data": {"models": [], "total_count": 0}}
        with patch.object(modelscope, "get_json", side_effect=[listing, readme, empty_models, empty_datasets]):
            context = modelscope.run_recall(self.payload)["context"]
        context["remaining_gaps"] = ["settings"]
        context["coverage"] = {"usage": {"receipt_path": context["repository_receipts"][1], "excerpt": "run train."}}
        result = modelscope.run_online(dict(self.payload, record=context))
        receipt = json.loads(Path(result["context"]["online_receipts"][0]).read_text())
        self.assertEqual(receipt["knowledge_ids"], ["settings"])
        with patch.object(modelscope.subprocess, "run") as process:
            repeated = modelscope.run_online(dict(self.payload, record=result["context"]))
        process.assert_not_called()
        self.assertEqual(repeated, result)
        self.assertEqual(gate.check(dict(self.payload, record=result["context"], phase="finish"))["covered"], ["usage"])

    def test_readme_covers_request_and_skips_online(self):
        listing = {"data": {"models": [{"id": "OneScience/ShockCast"}], "total_count": 1}}
        readme = {"data": {"id": "OneScience/ShockCast", "owner": "OneScience", "readme": "Training usage: run train."}}
        with patch.object(modelscope, "get_json", side_effect=[listing, readme]) as provider:
            result = modelscope.run_recall(self.payload)
        self.assertEqual(provider.call_count, 2)
        record = result["context"]
        record["remaining_gaps"] = []
        record["coverage"] = {"usage": {"receipt_path": record["repository_receipts"][1], "excerpt": "run train."}}
        with patch.object(modelscope.subprocess, "run") as online:
            completed = modelscope.run_online(dict(self.payload, record=record))
        online.assert_not_called()
        self.assertEqual(completed["covered"], ["usage"])

    def test_resolved_requires_actual_content_coverage(self):
        self.failed_modelscope()
        self.record.update(remaining_gaps=[], fallback_resolution="resolved")
        with self.assertRaises(gate.GateError) as caught:
            gate.check(dict(self.payload, phase="finish"))
        self.assertEqual(caught.exception.code, "COVERAGE_EVIDENCE_REQUIRED")

    def test_multiline_abstract_and_fulltext_coverage_preserve_source_integrity(self):
        self.failed_modelscope()
        self.record.update(remaining_gaps=[], fallback_resolution="resolved")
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
            self.assertTrue(gate.check(dict(self.payload, phase="finish"))["ok"])
        fulltext.write_text("changed", encoding="utf-8")
        with self.assertRaises(gate.GateError) as caught:
            gate.check(dict(self.payload, phase="finish"))
        self.assertEqual(caught.exception.code, "INVALID_ONLINE_RECEIPT")


if __name__ == "__main__":
    unittest.main()

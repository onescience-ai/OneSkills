"""Protocol behavior checks; real endpoint smoke checks are run separately."""
import contextlib
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import urllib.error


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/modelscope_knowledge.py"
spec = importlib.util.spec_from_file_location("modelscope_knowledge", SCRIPT)
knowledge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(knowledge)


def listing(rows, total=None):
    return {"success": True, "data": {"models": rows, "total_count": len(rows) if total is None else total}}


def detail(text="# Model\nshape: [B, C, H, W]"):
    return {"success": True, "request_id": "server-receipt", "data": {
        "id": "OneScience/example", "owner": "OneScience", "readme": text}}


class ModelScopeKnowledgeTests(unittest.TestCase):
    def test_namespace_filter_and_pagination(self):
        with patch.object(knowledge, "get_json", side_effect=[
            listing([{"id": "OneScience/example"}, {"id": "Other/example"}], total=51),
            listing([{"id": "OneScience/example2"}], total=51),
        ]) as get:
            result = knowledge.search("model", "example")
        self.assertTrue(result["search_complete"])
        self.assertEqual([r["id"] for r in result["candidates"]], ["OneScience/example", "OneScience/example2"])
        self.assertIn("owner=OneScience", get.call_args_list[0].args[0])
        self.assertIn("page_number=2", get.call_args_list[1].args[0])

    def test_truncated_pagination_is_not_absence(self):
        with patch.object(knowledge, "get_json", return_value=listing([], total=120)):
            result = knowledge.search("model", "anything", max_pages=1)
        self.assertEqual(result["status"], "partial")
        self.assertFalse(result["search_complete"])

    def test_late_failure_keeps_candidates(self):
        with patch.object(knowledge, "get_json", side_effect=[
            listing([{"id": "OneScience/example"}], total=100),
            knowledge.KnowledgeError("unavailable", "network_error"),
        ]):
            result = knowledge.search("model", "example")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(len(result["candidates"]), 1)

    def test_catalog_searches_tags_and_reports_candidate_truncation(self):
        rows = [{"id": "OneScience/a", "tags": ["precipitation"]},
                {"id": "OneScience/b", "description": "precipitation"},
                {"id": "OneScience/irrelevant"}]
        with patch.object(knowledge, "get_json", return_value=listing(rows)) as get:
            result = knowledge.search("model", "precipitation", catalog=True, limit=1)
        self.assertEqual(result["status"], "found")
        self.assertTrue(result["candidates_truncated"])
        self.assertNotIn("search=", get.call_args.args[0])

    def test_readme_identity_and_type_specific_endpoint(self):
        with patch.object(knowledge, "get_json", return_value=detail()) as get:
            result = knowledge.readme("dataset", "OneScience/example")
        self.assertTrue(result["verified_online"])
        self.assertIn("shape: [B, C, H, W]", result["content"])
        self.assertEqual(get.call_args.args[0], "/datasets/OneScience/example")
        self.assertEqual(result["readme_sha256"], hashlib.sha256(result["readme"].encode()).hexdigest())
        wrong = detail()
        wrong["data"]["id"] = "Other/example"
        with patch.object(knowledge, "get_json", return_value=wrong):
            with self.assertRaisesRegex(knowledge.KnowledgeError, "identity_mismatch"):
                knowledge.readme("model", "OneScience/example")

    def test_empty_readme_is_not_verified(self):
        with patch.object(knowledge, "get_json", return_value=detail(" \n")):
            result = knowledge.readme("model", "OneScience/example")
        self.assertEqual(result["status"], "readme_missing")
        self.assertFalse(result["verified_online"])

    def test_related_dataset_requires_explicit_reference(self):
        text = """Model OneScience/DoNotGuess
https://modelscope.cn/datasets/OneScience/airfrans.
modelscope download --dataset 'OneScience/weather'
modelscope download --dataset=OneScience/climate
"""
        self.assertEqual(knowledge.related_datasets(text),
                         ["OneScience/airfrans", "OneScience/climate", "OneScience/weather"])

    def test_artifacts_separate_model_dataset_and_keep_full_text(self):
        with tempfile.TemporaryDirectory() as directory:
            receipts = []
            for repo_type in ("model", "dataset"):
                with patch.object(knowledge, "get_json", return_value=detail("# 正文\n" * 10000)):
                    result = knowledge.readme(repo_type, "OneScience/example", request_id="test-recall")
                knowledge.save_result(result, directory)
                stored = json.loads(Path(result["receipt_path"]).read_text())
                self.assertEqual(Path(stored["readme_path"]).read_text(), result["readme"])
                receipts.append(result["receipt_path"])
            self.assertNotEqual(*receipts)

    def test_invalid_namespace_and_path_are_rejected(self):
        for repo_id in ("Other/example", "OneScience/..", "OneScience/a/b", "OneScience/a?x=1"):
            with self.assertRaises(knowledge.KnowledgeError):
                knowledge.readme("model", repo_id)

    def test_skill_directory_is_not_an_output_target(self):
        with self.assertRaisesRegex(knowledge.KnowledgeError, "outside the skill"):
            knowledge.save_result({"request_id": "test"}, SCRIPT.parents[1])

    def test_auth_and_not_found_do_not_retry_or_leak_tokens(self):
        for code, status in ((401, "auth_required"), (403, "auth_required"), (404, "not_found")):
            error = urllib.error.HTTPError("https://example.invalid", code, "secret", {}, None)
            with patch.object(knowledge.urllib.request, "urlopen", side_effect=error) as get:
                with self.assertRaises(knowledge.KnowledgeError) as caught:
                    knowledge.get_json("/models")
            self.assertEqual(caught.exception.status, status)
            self.assertNotIn("secret", str(caught.exception))
            self.assertEqual(get.call_count, 1)

    def test_server_errors_have_bounded_retries(self):
        with patch.object(knowledge.urllib.request, "urlopen", side_effect=lambda *a, **k:
                          (_ for _ in ()).throw(urllib.error.HTTPError("https://example.invalid", 503, "", {}, None))) as get:
            with patch.object(knowledge.time, "sleep"):
                with self.assertRaises(knowledge.KnowledgeError) as caught:
                    knowledge.get_json("/models")
        self.assertEqual(get.call_count, 2)
        self.assertEqual(caught.exception.status, "unavailable")

    def test_cli_network_failure_returns_json_for_fallback(self):
        with patch.object(knowledge, "get_json", side_effect=knowledge.KnowledgeError("unavailable", "network_error")):
            with contextlib.redirect_stdout(io.StringIO()) as output:
                code = knowledge.main(["readme", "--repo-type", "model", "--repo-id", "OneScience/example"])
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(output.getvalue())["status"], "unavailable")

    def test_cli_persists_expected_readme_failures_with_identity(self):
        for status in ("not_found", "auth_required", "unavailable"):
            with self.subTest(status=status), tempfile.TemporaryDirectory() as directory:
                with patch.object(knowledge, "get_json", side_effect=knowledge.KnowledgeError(status, "expected_failure")):
                    with contextlib.redirect_stdout(io.StringIO()) as output:
                        code = knowledge.main(["readme", "--repo-type", "model", "--repo-id", "OneScience/example",
                                               "--request-id", "recall", "--session-id", "session", "--gap-id", "usage",
                                               "--output-dir", directory])
                result = json.loads(output.getvalue())
                self.assertEqual(code, 0)
                stored = json.loads(Path(result["receipt_path"]).read_text())
                self.assertEqual(stored["status"], status)
                self.assertEqual(stored["operation"], "readme")
                self.assertEqual(stored["namespace"], "OneScience")
                self.assertEqual(stored["repo_id"], "OneScience/example")
                self.assertEqual(stored["session_id"], "session")
                self.assertEqual(stored["knowledge_ids"], ["usage"])
                self.assertEqual(Path(result["receipt_path"]).name, "readme_result.json")

    def test_cli_persists_search_failure_and_does_not_receipt_invalid_request(self):
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(knowledge, "get_json", side_effect=knowledge.KnowledgeError("unavailable", "network_error")):
                with contextlib.redirect_stdout(io.StringIO()) as output:
                    code = knowledge.main(["search", "--repo-type", "dataset", "--query", "example",
                                           "--request-id", "recall", "--output-dir", directory])
            result = json.loads(output.getvalue())
            self.assertEqual(code, 0)
            self.assertEqual(result["query"], "example")
            self.assertEqual(Path(result["receipt_path"]).name, "search_result.json")
            self.assertTrue(Path(result["receipt_path"]).exists())
            with contextlib.redirect_stdout(io.StringIO()) as output:
                code = knowledge.main(["readme", "--repo-type", "model", "--repo-id", "Other/example",
                                       "--output-dir", directory])
            self.assertEqual(code, 2)
            self.assertNotIn("receipt_path", json.loads(output.getvalue()))

    def test_restricted_python_uses_managed_transport(self):
        with patch.object(knowledge, "TRANSPORT", "auto"):
            with patch.object(knowledge.urllib.request, "urlopen", side_effect=urllib.error.URLError(PermissionError())):
                with patch.object(knowledge, "curl_response", return_value=json.dumps(detail()).encode()) as fetch:
                    result = knowledge.readme("model", "OneScience/example")
        self.assertTrue(result["verified_online"])
        fetch.assert_called_once()

    def test_curl_credentials_use_stdin_and_http_errors_remain_classified(self):
        response = type("Response", (), {"returncode": 0, "stdout": b'{}\n403'})()
        with patch.dict(knowledge.os.environ, {"MODELSCOPE_API_TOKEN": "secret-test-token"}):
            with patch.object(knowledge, "TRANSPORT", "curl"):
                with patch.object(knowledge.subprocess, "run", return_value=response) as run:
                    with self.assertRaises(knowledge.KnowledgeError) as caught:
                        knowledge.get_json("/models")
        self.assertEqual(caught.exception.status, "auth_required")
        self.assertNotIn("secret-test-token", " ".join(run.call_args.args[0]))
        self.assertIn(b'secret-test-token', run.call_args.kwargs['input'])


if __name__ == "__main__":
    unittest.main()

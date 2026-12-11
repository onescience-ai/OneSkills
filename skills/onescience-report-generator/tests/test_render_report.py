"""Behavioral checks for ordinary reports without experiment or claim packages."""

import base64
import csv
import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/render_report.py"
SPEC = importlib.util.spec_from_file_location("render_report", SCRIPT)
renderer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(renderer)


class ReportTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.sources = self.root / "sources"
        self.sources.mkdir()
        self.output = self.root / "delivery"

    def test_plain_report_needs_no_scientific_package(self):
        result = renderer.render({"title": "工作进度", "sections": [
            {"title": "完成内容", "text": "实现已交付，未执行训练。"}]}, self.sources, self.output)
        self.assertEqual(result["status"], "success")
        self.assertEqual(set(result), {"status", "artifacts"})
        self.assertEqual([Path(row["path"]).name for row in result["artifacts"]], ["report.md"])
        self.assertEqual({path.name for path in self.output.iterdir()}, {"report.md"})
        self.assertIn("未执行训练", (self.output / "report.md").read_text())
        self.assertFalse((self.output / "claim_evidence.json").exists())

    def test_actual_multiformat_delivery_values_sources_and_hashes(self):
        evidence = b'{"status":"completed"}'
        (self.sources / "receipt.json").write_bytes(evidence)
        png = base64.b64decode("iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+a3XcAAAAASUVORK5CYII=")
        (self.sources / "figure.png").write_bytes(png)
        request = {
            "title": "运行资源汇总", "formats": ["markdown", "html", "csv"],
            "scope": "仅已提供的计量结果",
            "sources": [{"id": "receipt", "path": "receipt.json", "attach": True,
                         "sha256": hashlib.sha256(evidence).hexdigest()},
                        {"id": "figure", "path": "figure.png"}],
            "sections": [{"title": "说明", "text": "已完成任务", "source_ids": ["receipt"]}],
            "tables": [{"id": "usage", "title": "资源", "columns": ["项目", "耗时 (s)"],
                        "rows": [["A,\nB", "1.2000"], ["未测", None]], "source_ids": ["receipt"]}],
            "figures": [{"source_id": "figure", "caption": "已有资源图"}],
            "limitations": ["未测量功耗。"],
        }
        result = renderer.render(request, self.sources, self.output)
        with (self.output / "table_001.csv").open(newline="") as stream:
            self.assertEqual(list(csv.reader(stream)), [["项目", "耗时 (s)"], ["A,\nB", "1.2000"], ["未测", ""]])
        html = (self.output / "report.html").read_text()
        self.assertIn("data:image/png;base64,", html)
        self.assertNotIn('src="http', html)
        self.assertIn("1.2000", html)
        self.assertIn("未测量功耗", html)
        self.assertEqual((self.output / "attachments/source_001.json").read_bytes(), evidence)
        self.assertEqual((self.output / "attachments/source_002.png").read_bytes(), png)
        for file in result["artifacts"]:
            self.assertEqual(hashlib.sha256(Path(file["path"]).read_bytes()).hexdigest(), file["sha256"])
        manifest = json.loads((self.output / "report_manifest.json").read_bytes())
        self.assertEqual(set(manifest), {"schema_version", "files", "sources", "limitations"})
        for file in manifest["files"]:
            self.assertEqual(set(file), {"path", "sha256"})
            self.assertEqual(hashlib.sha256((self.output / file["path"]).read_bytes()).hexdigest(), file["sha256"])
        self.assertEqual(manifest["sources"][0]["sha256"], hashlib.sha256(evidence).hexdigest())

    def test_missing_optional_material_is_partial_not_fabricated(self):
        request = {"title": "资料汇总", "sources": [{"id": "absent", "path": "missing.csv", "required": False}],
                   "sections": [{"title": "已知限制", "text": "没有可用的测量结果", "source_ids": ["absent"]}]}
        result = renderer.render(request, self.sources, self.output)
        self.assertEqual(result["status"], "partial")
        self.assertTrue(result["missing"])
        self.assertIn("absent", result["missing"][0])
        self.assertEqual([Path(row["path"]).name for row in result["artifacts"]], ["report.md"])
        self.assertIn("unavailable", (self.output / "report.md").read_text())

    def test_untrusted_content_is_text_and_source_html_is_not_executed(self):
        attack = '<script>alert("x")</script>'
        (self.sources / "view.html").write_text(attack)
        request = {"title": attack, "formats": ["html", "markdown"],
                   "sources": [{"id": "view", "path": "view.html", "attach": True}],
                   "sections": [{"title": "材料", "text": attack}],
                   "tables": [{"id": "table", "title": "已有表", "columns": [attack], "rows": [[attack]]}]}
        renderer.render(request, self.sources, self.output)
        html = (self.output / "report.html").read_text()
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertNotIn("<script>", (self.output / "report.md").read_text())
        self.assertEqual((self.output / "attachments/source_001.html").read_text(), attack)

    def test_path_escape_hash_mismatch_and_missing_required_fail_before_writing(self):
        (self.root / "outside.txt").write_text("outside")
        (self.sources / "escape.txt").symlink_to(self.root / "outside.txt")
        (self.sources / "inside.txt").write_text("real evidence")
        for source in ({"id": "a", "path": "../outside.txt", "required": False},
                       {"id": "a", "path": "escape.txt", "required": False},
                       {"id": "a", "path": "inside.txt", "sha256": "wrong"},
                       {"id": "a", "path": "missing.txt"}):
            with self.subTest(source=source), self.assertRaises(ValueError):
                renderer.render({"title": "材料", "sources": [source]}, self.sources, self.output)
            self.assertFalse(self.output.exists())

    def test_invalid_formats_tables_references_and_overwrite_are_rejected(self):
        cases = [{"formats": ["pdf"]}, {"formats": ["csv"]},
                 {"tables": [{"id": "t", "title": "bad", "columns": ["x"], "rows": [[1, 2]]}]},
                 {"sections": [{"title": "bad", "source_ids": ["undeclared"]}]}]
        for extra in cases:
            with self.subTest(extra=extra), self.assertRaises(ValueError):
                renderer.render({"title": "报告", **extra}, self.sources, self.output)
            self.assertFalse(self.output.exists())
        renderer.render({"title": "原始交付"}, self.sources, self.output)
        with self.assertRaises(FileExistsError):
            renderer.render({"title": "覆盖"}, self.sources, self.output)
        self.assertIn("原始交付", (self.output / "report.md").read_text())

    def test_explicit_single_file_manifest_preserves_optional_missing_sources(self):
        request = {"title": "资料交付", "sources": [{"id": "missing", "path": "absent.txt", "required": False}]}
        result = renderer.render(request, self.sources, self.output, manifest=True)
        manifest = json.loads((self.output / "report_manifest.json").read_bytes())
        self.assertEqual(result["status"], "partial")
        self.assertEqual(manifest["sources"][0]["status"], "unavailable")
        self.assertNotIn("sha256", manifest["sources"][0])
        self.assertEqual(len(result["artifacts"]), 2)

    def test_cli_from_another_directory(self):
        path = self.root / "request.json"
        path.write_text(json.dumps({"title": "流程总结", "formats": ["html"]}))
        completed = subprocess.run([sys.executable, "-B", str(SCRIPT), "--request", str(path),
                                    "--artifact-root", str(self.sources), "--output-dir", str(self.output)],
                                   cwd=self.root, check=True, capture_output=True, text=True)
        result = json.loads(completed.stdout)
        self.assertEqual(result["status"], "success")
        self.assertEqual(len(result["artifacts"]), 1)
        artifact = result["artifacts"][0]
        self.assertEqual(artifact["sha256"], hashlib.sha256(Path(artifact["path"]).read_bytes()).hexdigest())


if __name__ == "__main__":
    unittest.main()

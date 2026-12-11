import json
from collections import Counter
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "offline_knowledge.py"
sys.path.insert(0, str(SCRIPT.parent))
import offline_knowledge


class OfflineKnowledgeTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.assets = self.root / "assets"
        self.corpus = self.root / "corpus"
        self.corpus.mkdir()
        self.write_model("cfd", "fno")
        self.write_model("matchem", "mace")

    def write_model(self, domain, name):
        model = self.assets / domain / "models" / name
        model.mkdir(parents=True)
        (model / "metadata.json").write_text(json.dumps({"name": name, "domain": domain, "type": "model"}))
        return model

    def write_topic(self, domain, name, content):
        card = self.assets / domain / "training" / name
        card.mkdir(parents=True)
        (card / "metadata.json").write_text(json.dumps({"name": name, "domain": domain, "type": "training"}))
        (card / "knowledge.md").write_bytes(content.encode("utf-8"))
        return card

    def run_cli(self, *args):
        run = subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], check=True, capture_output=True, text=True)
        return json.loads(run.stdout)

    def locate(self, request, *args):
        return self.run_cli("locate", "--assets", self.assets, "--request", request, *args)

    def recall(self, request, *args):
        return self.run_cli("recall", "--assets", self.assets, "--request", request, *args)

    def search(self, *args):
        return self.run_cli("search", "--source", self.corpus, *args)

    def test_domain_summary_ignores_example_model(self):
        card = self.assets / "cfd/training/training-strategy"
        card.mkdir(parents=True)
        (card / "knowledge.md").write_text("training")
        result = self.locate("总结流体领域的训练策略，例如 FNO", "--topic", "training-strategy")
        self.assertEqual(result["scope"], "domain")
        self.assertFalse(result["selection_required"])
        self.assertEqual(result["targets"], [{
            "topic": "training-strategy", "relative_path": "cfd/training/training-strategy/knowledge.md",
            "metadata_path": "cfd/training/training-strategy/metadata.json", "exists": True, "metadata_exists": False,
        }])

    def test_domain_inventory_is_not_selection(self):
        result = self.locate("检索材料领域通用训练策略")
        self.assertEqual(result["domain"], "matchem")
        self.assertTrue(result["selection_required"])
        self.assertEqual(len(result["targets"]), 7)

    def test_common_maintenance_resolves_to_general_only(self):
        self.write_topic("general", "training-strategy", "# Existing common strategy\n")
        result = self.locate("沉淀机器学习、深度学习等模型训练相关知识", "--topic", "training-strategy")
        self.assertEqual((result["status"], result["scope"], result["domain"]), ("ready", "common", "general"))
        self.assertEqual(result["targets"], [{
            "topic": "training-strategy", "relative_path": "general/training/training-strategy/knowledge.md",
            "metadata_path": "general/training/training-strategy/metadata.json", "exists": True, "metadata_exists": True,
        }])
        result = self.locate("跨领域通用训练知识", "--topic", "evaluation")
        self.assertEqual(result["scope"], "common")
        self.assertFalse(result["targets"][0]["exists"])
        self.assertFalse((self.assets / "general/training/evaluation").exists())
        conflict = self.locate("通用训练知识", "--scope", "common", "--domain", "cfd")
        self.assertEqual(conflict["reason"], "conflicting_scope_and_domain")

    def test_recall_works_from_a_common_only_assets_root(self):
        self.assets = self.root / "common-only"
        self.write_topic("general", "evaluation", "# Common evaluation\n")
        result = self.recall("", "--domain", "general", "--topic", "evaluation")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["matched_resources"][0]["content"], "# Common evaluation\n")

    def test_recall_returns_exact_content_for_all_scopes_without_writing(self):
        common = "# 通用评估\r\n\r\nEvidence: [public source](example.md).\r\n"
        domain = "# CFD evaluation\n\nEvaluate independent trajectories.\n"
        model = "# MACE training\n\nTraining support for v0.3.13.\n"
        self.write_topic("general", "evaluation", common)
        self.write_topic("cfd", "evaluation", domain)
        (self.assets / "matchem/models/mace/training.md").write_text(model, encoding="utf-8")

        def snapshot():
            return {
                entry.relative_to(self.assets): (entry.stat().st_mtime_ns, entry.read_bytes() if entry.is_file() else None)
                for entry in self.assets.rglob("*")
            }

        before = snapshot()
        for scope, request, selection, path, content in (
            ("common", "实时获取通用训练评估知识", ("--topic", "evaluation"), "general/training/evaluation/knowledge.md", common),
            ("domain", "实时获取流体领域通用训练评估知识", ("--topic", "evaluation"), "cfd/training/evaluation/knowledge.md", domain),
            ("model", "即时查看 MACE 的训练知识", (), "matchem/models/mace/training.md", model),
        ):
            with self.subTest(scope=scope):
                result = self.recall(request, *selection)
                self.assertEqual((result["status"], result["scope"]), ("success", scope))
                self.assertEqual(result["missing"], [])
                self.assertEqual([(item["path"], item["content"]) for item in result["matched_resources"]],
                                 [(f"assets/{path}", content)])
        self.assertEqual(snapshot(), before)

    def test_recall_returns_partial_model_docs_and_never_substitutes(self):
        self.write_topic("general", "optimization", "# Common optimization\n")
        model_dir = self.assets / "matchem/models/mace"
        (model_dir / "spec.md").write_text("Model spec, not training evidence.")
        (model_dir / "training.md").write_text("# Training evidence\n")
        result = self.recall("返回 MACE 的完整训练知识")
        self.assertEqual(result["status"], "partial")
        self.assertEqual([item["path"] for item in result["matched_resources"]], ["assets/matchem/models/mace/training.md"])
        self.assertEqual(result["missing"], [{"path": "assets/matchem/models/mace/optimization.md", "reason": "not_found"}])
        result = self.recall("流体领域通用调优知识", "--topic", "optimization")
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["matched_resources"], [])
        self.assertEqual(result["missing"], [{"path": "assets/cfd/training/optimization/knowledge.md", "reason": "not_found"}])

    def test_recall_requires_topic_and_rejects_empty_or_unsafe_files(self):
        card = self.write_topic("general", "evaluation", "\n\t")
        unselected = self.recall("返回通用训练知识")
        self.assertEqual(unselected["reason"], "topic_required")
        self.assertEqual(unselected["matched_resources"], [])
        empty = self.recall("返回通用训练知识", "--topic", "evaluation")
        self.assertEqual(empty["missing"], [{"path": "assets/general/training/evaluation/knowledge.md", "reason": "empty"}])
        outside = self.root / "outside.md"
        outside.write_text("not allowed")
        (card / "knowledge.md").unlink()
        (card / "knowledge.md").symlink_to(outside)
        rejected = self.recall("返回通用训练知识", "--topic", "evaluation")
        self.assertEqual(rejected["reason"], "unsafe_or_unreadable_target")
        self.assertEqual(rejected["matched_resources"], [])

    def test_model_defaults_to_training_and_handles_optimization(self):
        training = self.locate("补充 MACE v0.3.13 的训练知识")
        self.assertEqual(training["targets"][0]["relative_path"], "matchem/models/mace/training.md")
        tuning = self.locate("梳理 MACE v0.3.13 的调优经验")
        self.assertEqual(tuning["targets"][0]["relative_path"], "matchem/models/mace/optimization.md")
        both = self.locate("梳理 MACE 的训练策略和调优")
        self.assertEqual([target["document"] for target in both["targets"]], ["training", "optimization"])
        self.assertFalse((self.assets / "matchem/models/mace/training.md").exists())

    def test_unknown_and_multiple_models_return_no_targets(self):
        unknown = self.locate("流体单模型 NewFlow 的训练知识", "--model", "newflow")
        self.assertEqual(unknown["reason"], "model_not_found")
        self.assertNotIn("targets", unknown)
        mismatch = self.locate("补充流体 MACE 的训练知识")
        self.assertEqual(mismatch["reason"], "model_domain_mismatch")
        self.assertNotIn("targets", mismatch)
        self.assertEqual(self.locate("流体 NewFlow 的训练知识")["reason"], "scope_not_identified")
        self.write_model("matchem", "fno")
        duplicate = self.locate("补充 FNO 的训练知识")
        self.assertEqual(duplicate["reason"], "ambiguous_model")
        self.assertEqual(set(duplicate["candidates"]), {"cfd/models/fno", "matchem/models/fno"})
        self.assertEqual(self.locate("补充 FNO 的训练知识", "--domain", "cfd")["domain"], "cfd")

    def test_registered_model_legacy_domain_and_family_alias_resolve_without_edits(self):
        model = self.write_model("climate", "pangu")
        metadata = model / "metadata.json"
        metadata.write_text(json.dumps({"name": "pangu", "domain": "meteorology", "type": "model"}))
        before = metadata.read_bytes()
        for request, options in (
            ("离线获取 Pangu-Weather 的训练知识", ()),
            ("", ("--scope", "model", "--domain", "climate", "--model", "pangu")),
            ("", ("--scope", "model", "--model", "pangu-weather")),
        ):
            with self.subTest(options=options):
                result = self.locate(request, *options)
                self.assertEqual(result["status"], "ready", result)
                self.assertEqual((result["domain"], result["model"]), ("climate", "pangu"))
                self.assertEqual(result["targets"][0]["relative_path"], "climate/models/pangu/training.md")
        self.assertEqual(metadata.read_bytes(), before)
        example = self.locate("总结气象领域通用训练策略，例如 Pangu-Weather", "--topic", "training-strategy")
        self.assertEqual(example["scope"], "domain", example)
        self.assertEqual(self.locate("Pangu-Weather-lite 训练知识")["reason"], "domain_not_identified")
        metadata.write_text(json.dumps({"name": "pangu", "domain": "bio", "type": "model"}))
        self.assertEqual(self.locate("Pangu-Weather 训练知识", "--scope", "model")["reason"], "model_not_found")

    def test_model_snapshot_versions_require_exact_positive_declarations(self):
        model = self.assets / "matchem/models/mace"
        commit = "git:" + "a" * 40
        paper = "arxiv:2211.02556v1"
        body = f"# Training\n\n## 适用范围\n\n- 适用版本：{commit}、{paper}\n\nNative training.\n\n## 证据来源\n\n- Other revision git:{'b'*40}\n"
        (model / "training.md").write_text(body)
        for version in (commit, paper):
            result = self.recall("MACE 训练知识", "--version", version)
            self.assertEqual(result["status"], "success", result)
            self.assertEqual(result["matched_resources"][0]["content"], body)
        for version in ("git:" + "b" * 40, "arxiv:2211.02556v2"):
            self.assertEqual(self.recall("MACE 训练知识", "--version", version)["missing"][0]["reason"], "version_not_covered")
        for version in ("git:aaaaaaa", "arxiv:2211.02556", "latest"):
            self.assertEqual(self.recall("MACE 训练知识", "--version", version)["reason"], "invalid_model_version")

    def test_registered_ocean_model_routes_to_existing_climate_directory(self):
        model = self.write_model("climate", "xihe")
        metadata = model / "metadata.json"
        metadata.write_text(json.dumps({"name": "xihe", "domain": "oceanography", "type": "model"}))
        before = metadata.read_bytes()
        result = self.locate("XiHe 训练知识", "--scope", "model", "--domain", "climate", "--model", "xihe")
        self.assertEqual(result["status"], "ready", result)
        self.assertEqual(result["targets"][0]["relative_path"], "climate/models/xihe/training.md")
        self.assertEqual(metadata.read_bytes(), before)

    def test_registered_biology_model_routes_without_metadata_changes(self):
        model = self.write_model("bio", "alphafold")
        metadata = model / "metadata.json"
        metadata.write_text(json.dumps({"name": "alphafold", "domain": "biology", "type": "model"}))
        before = metadata.read_bytes()
        result = self.locate("AlphaFold 训练知识", "--scope", "model", "--domain", "bio", "--model", "alphafold")
        self.assertEqual(result["status"], "ready", result)
        self.assertEqual(result["targets"][0]["relative_path"], "bio/models/alphafold/training.md")
        self.assertEqual(metadata.read_bytes(), before)

    def test_model_published_paper_doi_is_an_explicit_source_identity(self):
        model = self.assets / "matchem/models/mace"
        version = "doi:10.1038/s41586-023-06184-4"
        body = f"# Training\n\n## 方法\n\n### 训练\n\n已有知识。\n\n## 参考来源\n\n- 知识适用版本：{version}\n"
        (model / "training.md").write_text(body)
        result = self.recall("MACE 训练知识", "--version", version)
        self.assertEqual(result["status"], "success", result)
        self.assertEqual(result["matched_resources"][0]["content"], body)
        result = self.recall("MACE 训练知识", "--version", "doi:10.1038/s41586-023-06184-5")
        self.assertEqual(result["missing"][0]["reason"], "version_not_covered")

    def test_model_version_recall_uses_explicit_declaration_in_sources(self):
        model = self.assets / "matchem/models/mace"
        body = ("# MACE：训练\n\n## 检查点与恢复\n\n### 优化器状态\n\n恢复优化器状态。\n\n"
                "## 参考来源\n\n- 知识适用版本：v0.3.13、arxiv:2211.02556v1\n"
                "- [作者论文 v0.3.99](https://example.org/v0.3.99)\n"
                "```text\n- 知识适用版本：v0.3.30\n```\n")
        (model / "training.md").write_text(body)
        before = (model / "training.md").read_bytes()
        for version in ("v0.3.13", "arxiv:2211.02556v1"):
            result = self.recall("MACE 训练知识", "--version", version)
            self.assertEqual(result["status"], "success", result)
            self.assertEqual(result["matched_resources"][0]["content"], body)
        for version in ("v0.3.99", "v0.3.30"):
            result = self.recall("MACE 训练知识", "--version", version)
            self.assertEqual(result["missing"][0]["reason"], "version_not_covered")
        self.assertEqual((model / "training.md").read_bytes(), before)

    def test_model_header_metadata_section_and_explicit_reference_recall(self):
        model = self.assets / "matchem/models/mace"
        references = model / "references"
        references.mkdir()
        header = "# MACE\n\n- 适用版本：v0.3.13\n- 证据类型：论文方法。\n\n"
        body = header + "## 训练策略\n\n### 官方方法\n\n方法保留优化器状态。[配方][recipe]\n\n## 参考来源\n\n- v0.3.99 是来源版本，不是覆盖声明。\n\n[recipe]: references/training-recipes.md\n"
        (model / "training.md").write_text(body)
        detail = header + "## 训练配方\n\n### 优化器\n\n优化器保留历史状态。\n\n## 参考来源\n\n公开资料。\n"
        (references / "training-recipes.md").write_text(detail)
        before = {p: p.read_bytes() for p in model.rglob('*') if p.is_file()}
        result = self.recall("MACE 训练知识", "--version", "v0.3.13", "--section", "训练策略/官方方法")
        self.assertEqual(result["status"], "success", result)
        self.assertTrue(result["matched_resources"][0]["content"].startswith("### 官方方法"))
        self.assertIn("[recipe]: references/training-recipes.md", result["matched_resources"][0]["content"])
        ref = self.recall("MACE 训练知识", "--reference", "references/training-recipes.md", "--section", "训练配方/优化器")
        self.assertEqual(ref["status"], "success", ref)
        self.assertEqual(ref["matched_resources"][0]["path"], "assets/matchem/models/mace/references/training-recipes.md")
        self.assertEqual(self.recall("MACE", "--version", "v0.3.99")["missing"][0]["reason"], "version_not_covered")
        self.assertEqual(self.recall("MACE", "--reference", "references/unlinked.md")["missing"][0]["reason"], "reference_not_linked")
        self.assertEqual(self.recall("MACE", "--reference", "implementations/run.md")["reason"], "invalid_model_reference")
        (references / "training-recipes.md").unlink()
        (references / "training-recipes.md").symlink_to(self.source if hasattr(self, "source") else self.root / "outside.md")
        self.assertEqual(self.recall("MACE", "--reference", "references/training-recipes.md")["missing"][0]["reason"], "reference_unavailable")
        for p, contents in before.items():
            if p.name != "training-recipes.md":
                self.assertEqual(p.read_bytes(), contents)

    def test_model_optimization_uses_only_an_explicitly_linked_specialist(self):
        model = self.assets / "matchem/models/mace"
        (model / "references").mkdir()
        (model / "training.md").write_text("# MACE\n\n- 适用版本：v0.3.13\n\n## 模型调优策略\n\n### 官方对照\n\n已有实验见[调优](references/optimization.md)。\n")
        specialist = model / "references/optimization.md"
        specialist.write_text("# MACE 调优\n\n- 适用版本：v0.3.13\n\n## 官方实验\n\n### 已有对照\n\n只对所给协议成立。\n")
        result = self.recall("MACE 调优知识", "--version", "v0.3.13")
        self.assertEqual(result["status"], "success", result)
        self.assertTrue(result["matched_resources"][0]["path"].endswith("/references/optimization.md"))
        (model / "training.md").write_text("# MACE\n\n没有明确链接该专项。\n")
        self.assertEqual(self.recall("MACE 调优知识")["status"], "failed")

    def test_mixed_intent_requires_separate_routes(self):
        result = self.locate("补充流体领域训练策略，并说明单模型 FNO 的官方配置")
        self.assertEqual(result["reason"], "ambiguous_scope")
        self.assertNotIn("targets", result)

    def test_model_and_domain_options_do_not_cross_target_boundaries(self):
        for request in ("补充 MACE 的训练策略", "补充材料领域 MACE 的训练策略"):
            with self.subTest(request=request):
                result = self.locate(request, "--topic", "training-strategy")
                self.assertEqual(result["reason"], "option_does_not_match_scope")
                self.assertNotIn("targets", result)
        self.assertEqual(self.locate("补充流体领域 MACE 的训练策略")["reason"], "model_domain_mismatch")
        inferred = self.locate("总结流体训练策略，例如 FNO", "--topic", "training-strategy")
        self.assertEqual(inferred["scope"], "domain")

    def test_model_version_recall_requires_an_affirmative_scope_declaration(self):
        model = self.assets / "matchem/models/mace"
        training = (
            "# MACE 训练\n\n## 适用范围\n\n适用于上游 `ACEsuit/mace` `v0.3.13` 的原生微调。\n"
            "v0.3.99 不适用；相关证据见 [v0.3.20](https://example.org/releases/v0.3.20)。\n"
            "```text\n- 适用版本：v0.3.30\n```\n\n## 证据来源\n\n- v0.3.21 是引用版本。\n"
        )
        (model / "training.md").write_text(training, encoding="utf-8")
        (model / "optimization.md").write_text("# Tuning\n\n## 适用范围\n\n- 适用版本：v0.3.99\n", encoding="utf-8")
        result = self.recall("查看 MACE 0.3.13 完整训练知识")
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["matched_resources"][0]["content"], training)
        self.assertEqual(result["missing"][0]["reason"], "version_not_covered")
        for value in ("v0.3.99", "v0.3.20", "v0.3.21", "v0.3.30", "v0.3.1"):
            with self.subTest(version=value):
                result = self.recall(f"查看 MACE {value} 的训练知识")
                self.assertEqual(result["matched_resources"], [])
                self.assertEqual(result["missing"][0]["documented"], ["0.3.13"])
        attached = self.recall("查看 MACE-v0.3.99 的训练知识")
        self.assertEqual(attached["missing"][0]["reason"], "version_not_covered")
        result = self.recall("查看 MACE v0.3.13 的训练知识", "--version", "v0.3.99")
        self.assertEqual(result["reason"], "ambiguous_version")
        self.assertEqual(self.recall("查看 MACE 训练知识，论文为 arXiv:2401.01234")["status"], "success")

    def test_rejects_symlink_targets(self):
        dest = self.root / "outside.md"
        dest.write_text("untouched")
        (self.assets / "cfd/models/fno/training.md").symlink_to(dest)
        result = self.locate("补充流体 FNO 训练内容", "--scope", "model")
        self.assertEqual(result["reason"], "unsafe_or_unreadable_target")
        self.assertNotIn("targets", result)
        self.assertEqual(dest.read_text(), "untouched")

    def test_search_ranks_relevant_content_and_reports_positions(self):
        paper = self.corpus / "paper.html"
        paper.write_text("<h1>Methods</h1><p>Rollout loss uses independent trajectories.</p><script>private_token</script>")
        (self.corpus / "train.yaml").write_text("seed: 42\nrollout: 2\n")
        (self.corpus / "weights.bin").write_text("rollout loss")
        result = self.search("--term", "ROLLOUT", "--term", "loss")
        self.assertEqual(result["matched_files"], 2)
        best, other = result["hits"]
        self.assertEqual(Path(best["path"]), paper)
        self.assertEqual(best["locator"], "extracted_text_line")
        self.assertIn("independent trajectories", best["snippet"])
        self.assertEqual(other["line"], 2)
        self.assertEqual(self.search("--term", "private_token")["status"], "no_hits")

    def test_missing_sources_and_scan_limits_are_visible(self):
        (self.corpus / "first.txt").write_text("train")
        (self.corpus / "second.txt").write_text("train")
        outside = self.root / "outside.txt"
        outside.write_text("outside_term")
        (self.corpus / "symlink.txt").symlink_to(outside)
        result = self.search("--source", "https://arxiv.org/abs/example", "--source", self.root / "missing",
                             "--term", "train", "--max-files", 1)
        self.assertTrue(result["scan_limit_reached"])
        self.assertEqual(result["files_scanned"], 1)
        self.assertEqual(result["skipped"], {})
        full = self.search("--source", "https://arxiv.org/abs/example", "--source", self.root / "missing",
                           "--term", "outside_term")
        self.assertEqual(full["skipped"], {"not_local_path": 1, "source_not_found": 1})
        self.assertEqual(full["status"], "no_hits")

    def test_search_finds_wrapped_phrases_and_reports_result_truncation(self):
        text = self.corpus / "paper.tex"
        text.write_text("Methods\nGradient   \naccumulation on each step.\n\nNo file ranking score is a fact.\n", encoding="utf-8")
        (self.corpus / "settings.yaml").write_text("gradient accumulation\n", encoding="utf-8")
        result = self.search("--term", "gradient accumulation", "--limit", "1")
        self.assertEqual((result["files_read"], result["matched_files"], result["hits_truncated"]), (2, 2, True))
        self.assertEqual((result["hits"][0]["line"], result["hits"][0]["end_line"]), (2, 3))
        self.assertEqual(self.search("--term", "step. No")["status"], "no_hits")

    def test_search_reports_missing_pdf_extractor_without_counting_file_as_read(self):
        (self.corpus / "paper.pdf").write_bytes(b"%PDF-1.4\n")
        args = offline_knowledge.argparse.Namespace(source=[str(self.corpus)], term=["rollout"], max_files=2, limit=2)
        with patch.object(offline_knowledge.shutil, "which", return_value=None), patch.object(offline_knowledge, "find_spec", return_value=None):
            result = offline_knowledge.search(args)
        self.assertEqual((result["files_scanned"], result["files_read"], result["skipped"]), (1, 0, {"pdf_extractor_unavailable": 1}))

    def test_pdf_extraction_routes_and_empty_text(self):
        pdf = self.corpus / "paper.pdf"
        pdf.write_bytes(b"%PDF-1.4\n")
        skipped = Counter()
        with patch.object(offline_knowledge, "find_spec", return_value=object()), patch.object(offline_knowledge.subprocess, "run") as run:
            run.return_value.stdout = b"Rollout\nPaper text\n"
            self.assertEqual(offline_knowledge.read_lines(pdf, "/mock/pdftotext", skipped), (["Rollout", "Paper text"], "extracted_text_line"))
            self.assertEqual(run.call_args.args[0], ["/mock/pdftotext", "-layout", "-l", "60", str(pdf), "-"])
            self.assertEqual(offline_knowledge.read_lines(pdf, None, skipped), (["Rollout", "Paper text"], "extracted_text_line"))
            self.assertIn("from pypdf import PdfReader", run.call_args.args[0][3])
            run.return_value.stdout = b"\n"
            self.assertIsNone(offline_knowledge.read_lines(pdf, None, skipped))
            self.assertEqual(skipped, {"pdf_has_no_extractable_text": 1})


if __name__ == "__main__":
    unittest.main()

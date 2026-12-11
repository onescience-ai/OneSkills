from argparse import Namespace
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/offline_knowledge.py"
TEMPLATE = SCRIPT.parents[3] / "docs/model-training-knowledge-plan.md"
sys.path.insert(0, str(SCRIPT.parent))
import knowledge_merge
import offline_knowledge


DOMAIN_TARGET = {"scope": "domain", "domain": "cfd", "topic": "training-strategy"}
COMMON_TARGET = {"scope": "common", "domain": "general", "topic": "training-strategy"}
MODEL_TARGET = {"scope": "model", "domain": "matchem", "model": "mace", "document": "training"}
DOMAIN_SCOPE = {"task": "非稳态流场", "data": "独立轨迹", "mode": "闭环训练"}
MODEL_SCOPE = {"version": "v0.3.13", "mode": "原生微调"}
PROBLEM = "阶段训练与课程安排"
STRATEGY = "单步到短闭环"
ANCHOR = "先建立单步基线，并保留独立轨迹用于验证。"
WRONG = "每阶段必须重置优化器。"
CORRECT = "继续训练时可以保留优化器状态。"
SUPPLEMENT = "增加闭环时长前记录短时误差，防止短时能力退化。"
OLD_MODEL = "原生微调必须重置优化器。"
CITATION = "[固定版本训练配置](https://example.org/training-config)"
SOURCE = "sources/checkouts/training/config.txt"
QUOTES = ["Preserve optimizer state when continuing the same run.",
          "Record short rollout error before extending the horizon.",
          "Training directly at the deployment horizon is a baseline."]


class KnowledgeMergeTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.assets = self.root / "assets"
        self.card = self.assets / "cfd/training/training-strategy"
        self.card.mkdir(parents=True)
        self.main = self.card / "knowledge.md"
        self.main.write_text(f"# 流体训练策略\n\n比较训练阶段。\n\n## {PROBLEM}\n\n### {STRATEGY}\n\n{ANCHOR}\n\n{WRONG}\n\n### 策略比较与选择\n\n固定计算预算后比较。\n\n## 参考来源\n\n- [旧来源](https://example.org/old)\n", encoding="utf-8")
        self.metadata = self.card / "metadata.json"
        self.metadata.write_text(json.dumps({"name": "training-strategy", "type": "training", "domain": "cfd",
            "version": "1.2.3", "visibility": "public", "created_at": "2020-01-01", "updated_at": "2020-01-02",
            "description": "适用于流场闭环训练的课程选择", "tags": self.tags("domain")}), encoding="utf-8")
        (self.assets / "general").mkdir()
        self.model = self.assets / "matchem/models/mace"
        self.model.mkdir(parents=True)
        (self.model / "metadata.json").write_text('{"name":"mace","type":"model","domain":"matchem"}\n', encoding="utf-8")
        (self.model / "spec.md").write_text("# Model spec\n", encoding="utf-8")
        self.source = self.root / SOURCE
        self.source.parent.mkdir(parents=True)
        self.source.write_text("\n".join(QUOTES) + "\n", encoding="utf-8")
        self.plan = self.root / "plan.json"

    def tags(self, scope):
        return ["model-training", f"train:scope:{scope}", "train:topic:training-strategy"]

    def edit(self, action, new, line, *, section=(PROBLEM, STRATEGY), scope=DOMAIN_SCOPE, old=None):
        evidence = {"source": SOURCE, "locator": {"line": line}, "quote": QUOTES[line - 1], "citation": CITATION,
                    "scope": dict(scope), "relation": "contradicts" if action == "correct" else "supports"}
        change = {"action": action, "claim": new, "new": new, "scope": dict(scope), "section": list(section),
                  "reason": "已按固定版本的实现和调用条件核对。", "evidence": [evidence]}
        if old is not None:
            change["old"] = old
        if action == "correct":
            change["old_scope"] = dict(scope)
        return change

    def snapshot(self):
        return {path.relative_to(self.assets): path.read_bytes() for path in self.assets.rglob("*") if path.is_file()}

    def cli(self, *args):
        result = subprocess.run([sys.executable, "-B", str(SCRIPT), *map(str, args)], capture_output=True, text=True, check=False)
        self.assertIn(result.returncode, {0, 1}, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(result.returncode, int(output["status"] in {"rejected", "write_failed"}))
        return output

    def merge(self, *changes, target=DOMAIN_TARGET, **options):
        self.plan.write_text(json.dumps(dict(target=target, changes=changes, **options), ensure_ascii=False), encoding="utf-8")
        return self.apply()

    def apply(self, token=None):
        args = ("--apply", token) if token else ()
        return self.cli("merge", "--assets", self.assets, "--plan", self.plan, "--template", TEMPLATE, *args)

    def assert_rejected(self, outcome, message):
        self.assertEqual(outcome["status"], "rejected", outcome)
        self.assertIn(message, outcome["reason"])
        self.assertEqual(outcome["written"], [])

    def test_fuses_sibling_and_supplement_without_rewriting_existing_text(self):
        old = self.snapshot()
        other = "按部署时长直接展开"
        supplement = self.edit("supplement", SUPPLEMENT, 2, old=ANCHOR)
        add = self.edit("new_strategy", "显存允许时直接按部署时长训练，作为分段课程的对照。", 3, section=(PROBLEM, other))
        preview = self.merge(supplement, add)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.snapshot(), old)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        after = self.main.read_text(encoding="utf-8")
        self.assertEqual(after.count(f"## {PROBLEM}\n"), 1)
        self.assertIn(f"{ANCHOR}\n\n{SUPPLEMENT}", after)
        self.assertIn(WRONG, after)
        self.assertLess(after.index(f"### {other}"), after.index("### 策略比较与选择"))
        self.assertEqual(after.split("## 参考来源\n", 1)[1].count(CITATION), 1)
        metadata = json.loads(self.metadata.read_text(encoding="utf-8"))
        self.assertEqual(set(metadata), knowledge_merge.METADATA_KEYS)
        self.assertEqual((metadata["version"], metadata["created_at"]), ("1.3.0", "2020-01-01"))
        snapshot = self.snapshot()
        self.assertEqual(self.apply()["status"], "no_changes")
        self.assertEqual(self.snapshot(), snapshot)

    def test_same_scope_correction_is_minimal_and_idempotent(self):
        before = self.main.read_text(encoding="utf-8").split("## 参考来源", 1)[0]
        correct = self.edit("correct", CORRECT, 1, old=WRONG)
        preview = self.merge(correct)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(preview["outcomes"][0]["old"], WRONG)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        after = self.main.read_text(encoding="utf-8").split("## 参考来源", 1)[0]
        self.assertEqual(after, before.replace(WRONG, f"{CORRECT} {CITATION}"))
        self.assertEqual(json.loads(self.metadata.read_text(encoding="utf-8"))["version"], "1.2.4")
        self.assertEqual(self.apply()["status"], "no_changes")

    def test_malformed_and_unverified_changes_are_rejected_without_writes(self):
        before = self.snapshot()
        base = self.edit("correct", CORRECT, 1, old=WRONG)
        for target, mutate, expected in (
            (DOMAIN_TARGET, lambda change: change["old_scope"].update(mode="不同训练模式"), "changes the old scope"),
            (DOMAIN_TARGET, lambda change: change["evidence"][0]["scope"].update(data="不同数据"), "evidence scope differs"),
            (DOMAIN_TARGET, lambda change: change["evidence"][0]["locator"].update(line=2), "not found at lines"),
            (DOMAIN_TARGET, lambda change: change["evidence"][0].update(source="missing.txt"), "missing.txt"),
            (DOMAIN_TARGET, lambda change: change.update(evidence=[]), "requires local evidence"),
            (DOMAIN_TARGET, lambda change: change.update(new="见 §4"), "numbered paper section"),
            (dict(DOMAIN_TARGET, topic="wrong-topic"), lambda change: None, "invalid_target_identifier"),
            (MODEL_TARGET, lambda change: None, "expected an object"),
            (dict(COMMON_TARGET, domain="cfd"), lambda change: None, "conflicting_scope_and_domain"),
        ):
            with self.subTest(message=expected):
                change = deepcopy(base)
                mutate(change)
                self.assert_rejected(self.merge(change, target=target), expected)
                self.assertEqual(self.snapshot(), before)

    def test_preserve_defer_do_not_create_or_bump_files(self):
        before = self.snapshot()
        deferred = {"action": "defer", "claim": "不同工况结果不可直接合并", "scope": DOMAIN_SCOPE, "reason": "场景不同"}
        result = self.merge(deferred, dict(deferred, action="preserve"))
        self.assertEqual(result["status"], "no_changes")
        self.assertEqual(len(result["outcomes"]), 2)
        self.assertEqual(self.snapshot(), before)

    def test_token_covers_target_and_source_snapshots(self):
        preview = self.merge(self.edit("supplement", SUPPLEMENT, 2, old=ANCHOR))
        self.assertEqual(preview["status"], "preview", preview)
        prior = self.source.read_bytes()
        self.source.write_bytes(prior + b"An unrelated source edit.\n")
        self.assert_rejected(self.apply(preview["preview_token"]), "preview token does not match")
        self.source.write_bytes(prior)
        self.main.write_bytes(self.main.read_bytes() + b"\nManual update.\n")
        snapshot = self.snapshot()
        self.assert_rejected(self.apply(preview["preview_token"]), "preview token does not match")
        self.assertEqual(self.snapshot(), snapshot)

    def test_write_failure_rolls_back_all_files_and_temp_artifacts(self):
        preview = self.merge(self.edit("supplement", SUPPLEMENT, 2, old=ANCHOR))
        self.assertEqual(preview["status"], "preview", preview)
        before = self.snapshot()
        actual_replace = knowledge_merge.os.replace

        def fail_metadata(source, destination):
            if destination == self.metadata:
                raise OSError("simulated interruption writing metadata")
            return actual_replace(source, destination)

        args = Namespace(assets=self.assets, template=TEMPLATE, plan=self.plan, apply=preview["preview_token"])
        with patch.object(knowledge_merge.os, "replace", side_effect=fail_metadata):
            result = knowledge_merge.run_merge(args, locate=offline_knowledge.locate, checked_path=offline_knowledge.checked_path,
                read_lines=offline_knowledge.read_lines, covered_versions=offline_knowledge.covered_versions,
                version_pattern=offline_knowledge.VERSION, version_key=offline_knowledge.version_key)
        self.assertEqual(result["status"], "write_failed", result)
        self.assertFalse(result["rollback_failed"])
        self.assertEqual(self.snapshot(), before)

    def test_creates_common_card_with_a_real_section_and_no_reference_folder(self):
        change = self.edit("new_strategy", "状态续训保留优化器的动量等内部变量，使后续更新衔接原有轨迹；只恢复权重不能表达这些状态。", 1,
                           section=("训练状态管理", "状态续训"), scope={"mode": "断点续训"})
        preview = self.merge(change, target=COMMON_TARGET, create={"title": "通用训练策略", "intro": "面向有状态优化器的恢复。",
            "description": "帮助判断是否为精确续训。", "tags": self.tags("common")})
        self.assertEqual(preview["status"], "preview", preview)
        self.assertFalse((self.assets / "general/training").exists())
        result = self.apply(preview["preview_token"])
        destination = self.assets / "general/training/training-strategy"
        self.assertEqual(result["status"], "applied", result)
        self.assertEqual({entry.name for entry in destination.iterdir()}, {"knowledge.md", "metadata.json"})
        self.assertEqual(json.loads((destination / "metadata.json").read_text(encoding="utf-8"))["version"], "1.0.0")
        self.assertEqual(self.apply()["status"], "no_changes")

    def common_review(self):
        card = self.assets / "general/training/training-strategy"
        card.mkdir(parents=True, exist_ok=True)
        main = card / "knowledge.md"
        old = "# 旧训练知识\n\n## 更新要求\n\n检查状态。[1]\n\n## 证据来源\n\n[1] 旧文档\n"
        main.write_text(old)
        metadata = json.loads(self.metadata.read_text())
        metadata.update(domain="general", tags=self.tags("common"))
        (card / "metadata.json").write_text(json.dumps(metadata))
        new = ("# 通用训练策略\n\n介绍有状态优化器的训练状态。\n\n## 训练状态管理\n\n"
               "### 状态续训\n\n优化器内部的动量影响更新轨迹，因此同一次训练的状态续接与只载入参数具有不同语义。 "
               f"{CITATION}\n\n## 参考来源\n\n- {CITATION}\n")
        change = self.edit("review", new, 1, section=(), scope={"mode": "续训"}, old=old)
        change["coverage"] = [{"section": ["训练状态管理", "状态续训"], "evidence": [0]}]
        return main, change

    def test_common_review_restructures_legacy_text_and_is_idempotent(self):
        main, change = self.common_review()
        before = self.snapshot()
        preview = self.merge(change, target=COMMON_TARGET)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(before, self.snapshot())
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        self.assertEqual(main.read_text(), change["new"])
        after = self.snapshot()
        self.assertEqual(self.apply()["status"], "no_changes")
        self.assertEqual(after, self.snapshot())
        self.assertEqual(self.apply(preview["preview_token"])["status"], "no_changes")

    def test_common_review_rejects_numeric_citations_uncovered_or_link_only_strategies(self):
        main, base = self.common_review()
        for mutate, message in (
            (lambda c: c.update(new=c["new"].replace("优化器", "优化器[1][2]", 1)), "numeric markers"),
            (lambda c: c.update(coverage=[]), "strategy evidence coverage"),
            (lambda c: c["coverage"][0].update(evidence=[1]), "invalid coverage"),
            (lambda c: c.update(new=c["new"].replace("### 状态续训", "### 仅链接\n\n" + CITATION + "\n\n### 状态续训")), "explanatory prose"),
            (lambda c: c.update(new=c["new"].replace("## 参考来源", "### 另一种方法\n\n另一种训练方法保留不同的状态。\n\n## 参考来源")), "every strategy"),
            (lambda c: c.update(old=c["old"] + "concurrent update"), "exact full previous"),
        ):
            with self.subTest(message=message):
                before = self.snapshot()
                change = deepcopy(base)
                mutate(change)
                self.assert_rejected(self.merge(change, target=COMMON_TARGET), message)
                self.assertEqual(before, self.snapshot())

    def test_common_review_token_rejects_concurrent_document_and_evidence_edits(self):
        main, change = self.common_review()
        preview = self.merge(change, target=COMMON_TARGET)
        main.write_text(main.read_text() + "\n其他维护者追加的内容\n")
        snapshot = self.snapshot()
        self.assert_rejected(self.apply(preview["preview_token"]), "exact full previous")
        self.assertEqual(snapshot, self.snapshot())
        main.write_text(change["old"])
        self.source.write_text(self.source.read_text() + "\nsource changed\n")
        self.assert_rejected(self.apply(preview["preview_token"]), "preview token does not match")

    def test_common_old_checklist_shape_is_rejected_but_new_knowledge_points_are_allowed(self):
        main, base = self.common_review()
        change = deepcopy(base)
        change["new"] = change["new"].replace("### 状态续训\n\n", "")
        before = self.snapshot()
        self.assert_rejected(self.merge(change, target=COMMON_TARGET), "requires H3 strategies")
        self.assertEqual(before, self.snapshot())
        base["new"] = base["new"].replace("训练状态管理", "新增的跨框架状态机制")
        base["coverage"][0]["section"][0] = "新增的跨框架状态机制"
        preview = self.merge(base, target=COMMON_TARGET)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        self.assertIn("新增的跨框架状态机制", main.read_text())

    def test_common_reference_has_substantive_summary_and_cannot_escape_topic(self):
        main, change = self.common_review()
        preview = self.merge(change, target=COMMON_TARGET)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        reference = "references/optimizer-state.md"
        link = self.edit("supplement", f"优化器状态与参数属于不同的状态集合。详细知识：[优化器状态]({reference})。", 1,
                         section=("训练状态管理", "状态续训"), scope={"mode": "续训"}, old=change["new"].splitlines()[8])
        detailed = dict(self.edit("new_strategy", "动量状态通过历史梯度影响后续参数变化，重置它会改变继续训练的更新轨迹。", 1,
                                section=("优化器内部状态", "动量状态"), scope={"mode": "续训"}), reference=reference)
        creates = {reference: {"title": "优化器状态", "intro": "区分状态与模型参数。"}}
        self.assert_rejected(self.merge(detailed, target=COMMON_TARGET, references=creates), "must be linked from a strategy")
        preview = self.merge(link, detailed, target=COMMON_TARGET, references=creates)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        self.assertTrue((main.parent / reference).is_file())
        self.assertEqual(self.apply()["status"], "no_changes")
        detailed["reference"] = "references/../../escape.md"
        self.assert_rejected(self.merge(detailed, target=COMMON_TARGET), "outside selected training topic")

    def test_domain_specialist_file_requires_link_from_strategy(self):
        reference = "references/rollout-budget.md"
        new = dict(self.edit("add_section", "在目标时长下记录有效样本与更新次数。", 3, section=("预算控制",)), reference=reference)
        creates = {reference: {"title": "展开预算", "intro": "比较不同展开长度的训练预算。"}}
        self.assert_rejected(self.merge(new, references=creates), "must be linked from a strategy")
        link = self.edit("supplement", f"控制训练预算的实现见[展开预算]({reference})。", 3, old=ANCHOR)
        preview = self.merge(link, new, references=creates)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        self.assertTrue((self.card / reference).is_file())
        self.assertEqual(self.apply()["status"], "no_changes")

    def test_model_new_file_can_add_real_training_sections(self):
        new = self.edit("new_strategy", "从训练检查点恢复时读取优化器状态，才能衔接同一训练模式下的更新轨迹。", 1,
                        section=("检查点与恢复", "优化器状态"), scope=MODEL_SCOPE)
        snapshot = self.snapshot()
        preview = self.merge(new, target=MODEL_TARGET, create={"title": "MACE：训练", "intro": "原生微调保留同一训练模式下的更新轨迹。", "versions": ["v0.3.13"],
                                                               "limitations": "其他运行模式尚未核对。"})
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        after = self.snapshot()
        self.assertEqual({path: after[path] for path in snapshot}, snapshot)
        self.assertIn(Path("matchem/models/mace/training.md"), after)
        knowledge = (self.model / "training.md").read_text()
        sources = (self.model / "training.provenance.json").read_text()
        self.assertNotIn("## 参考来源", knowledge)
        self.assertNotIn(CITATION, knowledge)
        self.assertNotIn("适用版本", knowledge)
        self.assertIn("https://example.org/training-config", sources)
        self.assertEqual(json.loads(sources)["documents"]["training.md"]["versions"], ["v0.3.13"])

    def test_model_incremental_edits_keep_evidence_in_provenance(self):
        main, review = self.model_review()
        preview = self.merge(review, target=MODEL_TARGET)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        anchor = "优化器内部状态影响继续训练的更新轨迹，只加载权重与完整状态续接具有不同含义。"
        change = self.edit("supplement", "继续训练时可以保留优化器状态。", 1, old=anchor,
                           section=("检查点与恢复", "优化器状态"), scope=MODEL_SCOPE)
        preview = self.merge(change, target=MODEL_TARGET)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        knowledge = main.read_text()
        sources = (self.model / "training.provenance.json").read_text()
        self.assertNotIn("## 参考来源", knowledge)
        self.assertIn(change["new"], knowledge)
        self.assertNotIn("https://", knowledge)
        self.assertIn("https://example.org/training-config", sources)
        self.assertEqual(self.apply()["status"], "no_changes")

    def test_model_git_snapshot_can_be_written_and_recalled_without_fake_release(self):
        commit = "git:" + "a" * 40
        scope = {"version": commit, "mode": "项目原生训练"}
        change = self.edit("new_strategy", "该固定提交的训练入口保留优化器状态，配置不能外推到其他修订。", 1,
                           section=("训练实现", "固定提交的入口"), scope=scope)
        preview = self.merge(change, target=MODEL_TARGET, create={"title": "MACE：训练", "intro": "项目原生训练保留优化器状态。", "versions": [commit], "limitations": "不对应上游发布版本。"})
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        result = self.cli("recall", "--assets", self.assets, "--scope", "model", "--model", "mace", "--version", commit)
        self.assertEqual(result["status"], "success", result)
        self.assertEqual(self.apply()["status"], "no_changes")

    def model_review(self):
        main = self.model / "training.md"
        old = f"# MACE\n\n## 适用范围\n\n- 适用版本：v0.3.13\n\n## 训练经验与恢复\n\n{OLD_MODEL}\n\n## 证据来源\n\n{CITATION}\n"
        main.write_text(old)
        new = ("# MACE：模型训练知识\n\n"
               "## 检查点与恢复\n\n### 优化器状态\n\n"
               "优化器内部状态影响继续训练的更新轨迹，只加载权重与完整状态续接具有不同含义。\n")
        change = self.edit("review", new, 1, section=(), scope=MODEL_SCOPE, old=old)
        change["coverage"] = [{"section": ["检查点与恢复", "优化器状态"], "evidence": [0]}]
        return main, change

    def test_model_review_keeps_source_metadata_out_of_knowledge(self):
        main, change = self.model_review()
        before = self.snapshot()
        preview = self.merge(change, target=MODEL_TARGET, source_policy={"allowed_urls": ["https://example.org/training-config"]})
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        self.assertEqual(main.read_text(), change["new"])
        self.assertEqual(json.loads((self.model / "training.provenance.json").read_text())["documents"]["training.md"]["versions"], ["v0.3.13"])
        self.assertEqual(self.apply()["status"], "no_changes")
        for path, content in before.items():
            if path != main.relative_to(self.assets):
                self.assertEqual((self.assets / path).read_bytes(), content)

    def test_model_official_source_policy_rejects_unapproved_repository(self):
        _, change = self.model_review()
        before = self.snapshot()
        change["evidence"][0]["citation"] = "[复现代码](https://github.com/onescience-ai/onescience/train.py)"
        result = self.merge(change, target=MODEL_TARGET, source_policy={"allowed_urls": ["https://github.com/author/official-model/"]})
        self.assert_rejected(result, "outside the requested official sources")
        self.assertEqual(self.snapshot(), before)

    def test_model_rejects_header_metadata_and_body_citations_without_writing(self):
        main, original = self.model_review()
        before = self.snapshot()
        for field in ("适用版本", "训练模式", "官方仓库快照", "证据类型", "适用范围"):
            with self.subTest(field=field):
                change = deepcopy(original)
                change["new"] = change["new"].replace("# MACE：模型训练知识\n", f"# MACE：模型训练知识\n\n- {field}：来源说明\n", 1)
                self.assert_rejected(self.merge(change, target=MODEL_TARGET), "not source metadata")
        for citation in (CITATION, "[1]", "https://example.org/training-config"):
            with self.subTest(citation=citation):
                change = deepcopy(original)
                change["new"] = change["new"].replace("不同含义。", "不同含义。" + citation)
                self.assert_rejected(self.merge(change, target=MODEL_TARGET), "citation")
        self.assertEqual(self.snapshot(), before)

    def test_model_evidence_mapping_stays_required_without_inline_citations(self):
        _, original = self.model_review()
        before = self.snapshot()
        change = deepcopy(original)
        change["coverage"] = []
        self.assert_rejected(self.merge(change, target=MODEL_TARGET), "strategy evidence coverage")
        change = deepcopy(original)
        change["coverage"][0]["evidence"] = [1]
        self.assert_rejected(self.merge(change, target=MODEL_TARGET), "invalid coverage evidence indexes")
        change = deepcopy(original)
        change["new"] += "\n## 参考来源\n\n" + CITATION + "\n"
        self.assert_rejected(self.merge(change, target=MODEL_TARGET), "model source sections")
        self.assertEqual(self.snapshot(), before)

    def test_model_training_reference_is_linked_versioned_and_structured(self):
        main, change = self.model_review()
        ref = "references/training-recipes.md"
        change["new"] = change["new"].replace("不同含义。\n", f"不同含义。\n\n详细知识：[训练配方]({ref})。\n")
        intro = "训练配方保留优化器状态。"
        skeleton = f"# 训练配方\n\n{intro}\n\n"
        detailed = self.edit("review", change["new"].replace("# MACE：模型训练知识", "# 训练配方").replace(f"\n详细知识：[训练配方]({ref})。\n", ""), 1,
                             section=(), scope=MODEL_SCOPE, old=skeleton)
        detailed.update(reference=ref, coverage=deepcopy(change["coverage"]))
        preview = self.merge(change, detailed, target=MODEL_TARGET, references={ref: {"title": "训练配方", "intro": intro, "versions": ["v0.3.13"]}})
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.apply(preview["preview_token"])["status"], "applied")
        self.assertTrue((main.parent / ref).is_file())
        self.assertFalse((main.parent / "implementations").exists())
        self.assertEqual(self.apply()["status"], "no_changes")

    def test_model_new_version_preserves_old_version_and_does_not_change_identity(self):
        training = self.model / "training.md"
        scope_text = "适用于上游 `ACEsuit/mace` `v0.3.13` 的原生微调。"
        training.write_text(f"# MACE：训练\n\n## 适用范围\n\n{scope_text}\n\n## 训练经验与恢复\n\n{OLD_MODEL}\n\n## 限制与缺口\n\n不覆盖其他模式。\n\n## 证据来源\n\n- [旧来源](https://example.org/old)\n", encoding="utf-8")
        new_scope = {"version": "v0.3.14", "mode": "原生微调"}
        correction = self.edit("correct", CORRECT, 1, old=OLD_MODEL, section=("训练经验与恢复",), scope=new_scope)
        self.assert_rejected(self.merge(correction, target=MODEL_TARGET), "version not declared")
        updated = ("# MACE：训练\n\n## 训练经验与恢复\n\n### 优化器状态\n\n"
                   f"`v0.3.13` 原生微调：{OLD_MODEL}\n\n"
                   "`v0.3.14` 原生微调可从检查点恢复优化器状态。\n")
        review = self.edit("review", updated, 1, old=training.read_text(), section=(), scope=new_scope)
        review["coverage"] = [{"section": ["训练经验与恢复", "优化器状态"], "evidence": [0]}]
        review["versions"] = ["v0.3.13", "v0.3.14"]
        before = self.snapshot()
        preview = self.merge(review, target=MODEL_TARGET)
        self.assertEqual(preview["status"], "preview", preview)
        result = self.apply(preview["preview_token"])
        self.assertEqual(result["written"], ["matchem/models/mace/training.md", "matchem/models/mace/training.provenance.json"])
        self.assertIn(OLD_MODEL, training.read_text(encoding="utf-8"))
        self.assertEqual(json.loads((self.model / "training.provenance.json").read_text())["documents"]["training.md"]["versions"], ["v0.3.13", "v0.3.14"])
        for path, content in before.items():
            if path != Path("matchem/models/mace/training.md"):
                self.assertEqual((self.assets / path).read_bytes(), content)
        self.assertEqual(self.apply()["status"], "no_changes")
        self.assert_rejected(self.merge(correction, target=MODEL_TARGET), "requires version and mode in the exact old claim")

    def test_source_removal_preserves_later_knowledge_and_linked_reference_versions(self):
        main = self.model / "training.md"
        ref = self.model / "references/training-recipes.md"
        ref.parent.mkdir()
        main.write_text("# MACE\n\n## 训练\n\n### 状态\n\n保留状态。[1][2]\n\n"
                        "配方见[专项](references/training-recipes.md)。\n\n"
                        "```text\n## 参考来源\n数组 [1]\n```\n\n"
                        "## 参考来源\n\n- 知识适用版本：v0.3.13\n- [1] [官方配置](https://example.org/config)\n- [2] 配套说明。\n\n"
                        "## 评价\n\n### 留出\n\n保留独立测试。\n")
        ref.write_text("# 配方\n\n## 参数\n\n### 学习率\n\n学习率为任务配置。\n\n"
                       "## 参考来源\n\n- 知识适用版本：v0.3.13\n- [配置](https://example.org/config)\n")
        unrelated = ref.parent / "architecture.md"
        unrelated.write_text("# 原有架构资料\n\n## 参考来源\n\n其他来源。\n")
        before = self.snapshot()
        preview = self.cli("remove-model-sources", "--assets", self.assets)
        self.assertEqual(preview["status"], "preview", preview)
        self.assertEqual(self.snapshot(), before)
        result = self.cli("remove-model-sources", "--assets", self.assets, "--apply", preview["preview_token"])
        self.assertEqual(result["status"], "applied", result)
        self.assertIn("## 评价\n", main.read_text())
        self.assertIn("保留状态。\n", main.read_text())
        self.assertIn("数组 [1]", main.read_text())
        self.assertEqual(len([entry for entry in knowledge_merge.headings(main.read_text()) if entry[1] == ("参考来源",)]), 0)
        self.assertNotIn("## 参考来源", ref.read_text())
        for path, content in before.items():
            if path not in {main.relative_to(self.assets), ref.relative_to(self.assets)}:
                self.assertEqual((self.assets / path).read_bytes(), content)
        for options in ((), ("--reference", "references/training-recipes.md")):
            recalled = self.cli("recall", "--assets", self.assets, "--model", "mace", "--version", "v0.3.13", *options)
            self.assertEqual(recalled["status"], "success", recalled)
        wrong = self.cli("recall", "--assets", self.assets, "--model", "mace", "--version", "v0.3.99")
        self.assertEqual(wrong["missing"][0]["reason"], "version_not_covered")
        self.assertEqual(self.cli("remove-model-sources", "--assets", self.assets)["status"], "no_changes")

    def test_source_removal_rejects_stale_preview_and_provenance(self):
        main, _ = self.model_review()
        original = main.read_text()
        preview = self.cli("remove-model-sources", "--assets", self.assets)
        main.write_text(original + "\n修改后的来源说明。\n")
        stale = self.cli("remove-model-sources", "--assets", self.assets, "--apply", preview["preview_token"])
        self.assert_rejected(stale, "preview token does not match")
        main.write_text(original)
        self.assertEqual(self.cli("remove-model-sources", "--assets", self.assets, "--apply", preview["preview_token"])["status"], "applied")
        main.write_text(main.read_text().replace(OLD_MODEL, "其他训练方法。"))
        result = self.cli("recall", "--assets", self.assets, "--model", "mace", "--version", "v0.3.13")
        self.assertEqual(result["missing"][0]["reason"], "version_not_covered")

    def test_model_merge_provenance_changes_invalidate_preview(self):
        main, review = self.model_review()
        initial = self.merge(review, target=MODEL_TARGET)
        self.assertEqual(self.apply(initial["preview_token"])["status"], "applied")
        change = self.edit("supplement", CORRECT, 1, old="优化器内部状态影响继续训练的更新轨迹，只加载权重与完整状态续接具有不同含义。",
                           section=("检查点与恢复", "优化器状态"), scope=MODEL_SCOPE)
        preview = self.merge(change, target=MODEL_TARGET)
        provenance = self.model / "training.provenance.json"
        data = json.loads(provenance.read_text())
        data["documents"]["training.md"]["sources"].append({"name": "并发补证", "url": "https://example.org/other"})
        provenance.write_text(json.dumps(data))
        self.assert_rejected(self.apply(preview["preview_token"]), "preview token does not match")
        self.assertNotIn(CORRECT, main.read_text())

    def test_model_provenance_write_failure_restores_knowledge(self):
        _, review = self.model_review()
        preview = self.merge(review, target=MODEL_TARGET)
        before = self.snapshot()
        replace = knowledge_merge.os.replace

        def fail_provenance(source, destination):
            if Path(destination).name == "training.provenance.json":
                raise OSError("provenance write failed")
            return replace(source, destination)

        args = Namespace(assets=self.assets, template=TEMPLATE, plan=self.plan, apply=preview["preview_token"])
        with patch.object(knowledge_merge.os, "replace", side_effect=fail_provenance):
            result = knowledge_merge.run_merge(args, locate=offline_knowledge.locate, checked_path=offline_knowledge.checked_path,
                read_lines=offline_knowledge.read_lines, covered_versions=offline_knowledge.covered_versions,
                version_pattern=offline_knowledge.VERSION, version_key=offline_knowledge.version_key)
        self.assertEqual(result["status"], "write_failed", result)
        self.assertEqual(result["rollback_failed"], [])
        self.assertEqual(self.snapshot(), before)

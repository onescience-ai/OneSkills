#!/usr/bin/env python3
"""Reconcile the editorial OneSkills migration plan with an immutable Git tree."""

import argparse
import json
import re
from collections import Counter
from fnmatch import fnmatchcase
from pathlib import Path

from build_skill_migration_manifest import tracked_skill_files


ROOT = Path(__file__).resolve().parents[3]
COMMIT = "773a52944ba4747a18bd4ae9ade53fff041adcbc"
ROW = re.compile(r"^\| `([^`]+/SKILL\.md)` \| ([一二三]) \| (新增|补强|知识|暂缓) \| (.+?) \|$")
ACTIONS = {"新增": "add", "补强": "extend", "知识": "knowledge", "暂缓": "defer"}
ACCEPTANCE = {
    "add": "发现 owner 元信息，通过 handoff、产物和适用的本地执行检查；未验证 adapter 不启用",
    "extend": "核对现有 owner 的职责与来源，检索或交接有专项回归，原路径保持兼容",
    "knowledge": "按任务召回有来源、适用条件、限制和使用决策的知识，不引入执行入口",
    "defer": "按落点描述执行复审门槛；未批准前不进入生产召回或执行",
}


def build_ledger(plan, source_root, landing_file):
    tracked = tracked_skill_files(source_root, COMMIT)
    groups = json.loads(landing_file.read_text(encoding="utf-8"))
    landings = {}
    for group in groups:
        for pattern in group["sources"]:
            matches = [path for path in tracked if fnmatchcase(path, pattern)]
            if not matches or any(path in landings for path in matches):
                raise ValueError(f"empty or overlapping landing selector: {pattern}")
            landings.update(dict.fromkeys(matches, group))
    rows = {}
    for line in plan.read_text(encoding="utf-8").splitlines():
        match = ROW.fullmatch(line)
        if match is None:
            continue
        source, batch, action_label, scope = match.groups()
        if source in rows:
            raise ValueError(f"duplicate plan entry: {source}")
        action = ACTIONS[action_label]
        landing = landings.get(source, {})
        artifacts = landing.get("artifacts", [])
        if any(not (ROOT / artifact).is_file() for artifact in artifacts):
            raise ValueError(f"missing landing artifact: {source}")
        if action != "defer" and not landing:
            raise ValueError(f"missing explicit owner: {source}")
        if (action == "defer") != (not landing):
            raise ValueError(f"deferred skill must not have a production landing: {source}")
        status = landing.get("status", "deferred")
        if status not in {"implemented", "partial", "pending", "deferred"}:
            raise ValueError(f"unknown status: {source}: {status}")
        if (status in {"implemented", "partial"}) != bool(artifacts):
            raise ValueError(f"status and artifact evidence disagree: {source}")
        rows[source] = {
            "source_path": source, "batch": "一二三".index(batch) + 1,
            "action": action, "scope": scope, "target_type": landing.get("type", "deferred"),
            "owners": landing.get("owners", ["onescience-primitive-distiller"]),
            "acceptance": landing.get("acceptance", ACCEPTANCE[action]),
            "implementation_status": status, "artifacts": artifacts,
        }
    if set(rows) != set(tracked) or set(landings) - set(rows) or len(rows) != 98:
        raise ValueError(f"inventory mismatch: missing={set(tracked) - set(rows)}, extra={set(rows) - set(tracked)}")
    return {
        "schema_version": 1,
        "source": {"repository": "Orchestra-Research/AI-Research-SKILLs", "commit": COMMIT, "license": "MIT"},
        "verification": "git ls-tree at fixed commit; no name-heuristic completion",
        "summary": {"skills": len(rows), "categories": len({name.split('/')[0] for name in rows}),
                    "actions": Counter(row["action"] for row in rows.values()),
                    "states": Counter(row["implementation_status"] for row in rows.values())},
        "skills": [rows[path] for path in tracked],
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    options = parser.parse_args()
    ledger = build_ledger(ROOT / "docs/orchestra-research-skills-distillation-plan.md", options.source_root,
                          Path(__file__).resolve().parents[1] / "assets/orchestra-landings.json")
    options.output.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(ledger["summary"], ensure_ascii=False))


if __name__ == "__main__":
    main()

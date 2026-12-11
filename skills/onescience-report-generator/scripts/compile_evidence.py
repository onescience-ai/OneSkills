#!/usr/bin/env python3
"""Compile a draft from explicit local evidence without claiming scientific validity."""

import argparse
import hashlib
import json
from pathlib import Path


REPRODUCIBILITY_FIELDS = {
    "code_revision": "代码版本", "effective_config": "生效配置", "data_split": "数据切分",
    "seed": "随机种子", "environment": "运行环境", "compute": "算力", "checkpoint": "权重与检查点",
}
AVAILABILITY = {"public": "已公开", "restricted": "受限", "not_archived": "未归档"}


def digest(path):
    hasher = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def index(rows):
    records = {}
    for row in rows:
        identity = row["id"]
        if not isinstance(identity, str) or not identity.strip() or any(char.isspace() for char in identity):
            raise ValueError("invalid evidence identity")
        if identity in records:
            raise ValueError(f"duplicate identity: {identity}")
        records[identity] = row
    return records


def json_text(payload):
    return json.dumps(payload, ensure_ascii=False, indent=2, allow_nan=False) + "\n"


def artifact_verifier(artifacts, root):
    root = root.resolve(strict=True)
    visited = {}

    def verify(identity, path_stack=frozenset()):
        if identity in visited:
            return visited[identity]
        if identity in path_stack:
            raise ValueError(f"cyclic derivation: {identity}")
        artifact = artifacts.get(identity)
        if artifact is None:
            return False
        relative = Path(artifact["path"])
        path = (root / relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(root):
            raise ValueError(f"artifact escapes authorized root: {identity}")
        parent_ids = artifact.get("derived_from", [])
        parents_verified = [verify(parent, path_stack | {identity}) for parent in parent_ids]
        if artifact["kind"] in {"analysis", "figure"} and not parent_ids:
            parents_verified.append(False)
        visited[identity] = (path.is_file() and digest(path) == artifact["sha256"].lower()
                             and all(parents_verified))
        return visited[identity]

    return verify


def reproducibility_record(run, verify):
    supplied = run["reproducibility"]
    if not isinstance(supplied, dict) or supplied.keys() - REPRODUCIBILITY_FIELDS.keys():
        raise ValueError("unknown run reproducibility fields")
    result = {}
    for field, item in supplied.items():
        if not isinstance(item, dict):
            raise ValueError(f"invalid reproducibility entry: {field}")
        record = {}
        for value_key, source_key in (("value", "artifact_id"), ("availability", "availability_artifact_id")):
            value, source = item.get(value_key), item.get(source_key)
            if value is not None and (not isinstance(value, str) or not value.strip()):
                raise ValueError(f"reproducibility {field}.{value_key} must be nonempty text")
            if value_key == "availability" and value is not None and value not in AVAILABILITY:
                raise ValueError(f"unknown reproducibility availability: {value}")
            if source is not None and (not isinstance(source, str) or not source.strip()):
                raise ValueError(f"reproducibility {field}.{source_key} must be an artifact id")
            if value and source and verify(source):
                record.update({value_key: " ".join(value.split()), source_key: source})
        result[field] = record
    return result


def reproducibility_lines(package, verify=None):
    if not any("reproducibility" in run for run in package["runs"]):
        return []
    lines = ["", "## 可复现性说明", "",
             "以下仅列已有运行记录及可用性凭证，不表示已独立复现。"]
    for run in package["runs"]:
        lines.extend(("", f"### `{run['id']}`", ""))
        recorded = run.get("reproducibility", {})
        for field, label in REPRODUCIBILITY_FIELDS.items():
            item = recorded.get(field, {})
            value, source = item.get("value"), item.get("artifact_id")
            availability, availability_source = item.get("availability"), item.get("availability_artifact_id")
            observed = (f"{value}（`{source}`）" if value and (verify is None or verify(source)) else
                        "未核实" if field in recorded else "缺失")
            access = (f"；可用性：{AVAILABILITY[availability]}（`{availability_source}`）"
                      if availability and (verify is None or verify(availability_source)) else "；可用性：未核实")
            lines.append(f"- {label}：{observed}{access}")
    return lines


def compile_evidence(request, root):
    artifacts = index(request["artifacts"])
    runs = index(request["runs"])
    claims = index(request["claims"])
    verify = artifact_verifier(artifacts, root)
    records = [{**record, "verified": verify(identity)} for identity, record in artifacts.items()]
    verified = {record["id"] for record in records if record["verified"]}
    compiled_runs = [{**run, "reproducibility": reproducibility_record(run, verify)}
                     if "reproducibility" in run else run for run in runs.values()]
    claim_rows = []
    for claim in claims.values():
        issues = []
        claim_kind = claim["kind"]
        if claim_kind not in {"exploratory", "comparative", "generalization", "negative"}:
            raise ValueError(f"unknown claim kind: {claim_kind}")
        evidence_ids = claim["artifact_ids"]
        if not evidence_ids or any(identity not in verified for identity in evidence_ids):
            issues.append("missing_or_unverified_evidence")
        selected_roles = [(role, runs.get(claim[role])) for role in ("candidate_run", "baseline_run")]
        for role, run in selected_roles:
            if run is None:
                issues.append(f"missing_{role}")
                continue
            if run["status"] != "completed" or run["result_identity"] != "research_result":
                issues.append("failed_as_negative" if claim_kind == "negative" and run["status"] == "failed"
                              else f"non_research_{role}")
            if not all(run.get(field) for field in ("protocol_id", "split_id", "data_id", "code_id", "environment_id")):
                issues.append(f"missing_run_identity_{role}")
            for field, kind in (("config_id", "config"), ("raw_result_id", "raw_result")):
                identity = run.get(field)
                if identity not in verified or artifacts[identity]["kind"] != kind:
                    issues.append(f"unverified_{field}_{role}")
            if claim_kind in {"generalization", "negative"} and run.get("split_role") != "confirmation":
                issues.append("scope_mismatch")
        candidate, baseline = (run for _, run in selected_roles)
        if candidate and baseline:
            if candidate["id"] == baseline["id"]:
                issues.append("self_comparison")
            if any(candidate.get(field) != baseline.get(field) for field in ("protocol_id", "split_id", "split_role")):
                issues.append("incomparable_protocol_or_split")
        claim_rows.append({**claim, "state": "insufficient" if issues else "pending_review",
                           "issues": list(dict.fromkeys(issues))})
    package = {"schema_version": 1, "question": request["question"], "runs": compiled_runs,
               "evidence_index_sha256": hashlib.sha256(json_text(records).encode("utf-8")).hexdigest(),
               "claims": claim_rows}
    for key in ("decisions", "limitations"):
        if request.get(key):
            package[key] = request[key]
    return package, records


def report(package):
    lines = ["# 科研证据报告（待独立审查）", "", "## 研究问题", "", package["question"], "",
             "## 试验记录", ""]
    for run in package["runs"]:
        lines.append(f"- `{run['id']}`: {run['status']} / {run.get('split_role', 'unknown')} / "
                     f"{run.get('result_identity', 'not_a_result')}; "
                     f"config={run.get('config_id')}; raw_result={run.get('raw_result_id')}")
    lines.extend(reproducibility_lines(package))
    lines += ["", "## 待审主张与证据缺口", ""]
    if not package["claims"]:
        lines.append("未取得可列入审查的主张。")
    for claim in package["claims"]:
        notes = ", ".join(claim["issues"]) or "结构检查完成，尚未审查科学含义"
        lines += [f"- `{claim['id']}` [{claim['state']}]: {claim['statement']}",
                  f"  对照: {claim['candidate_run']} / {claim['baseline_run']}; "
                  f"证据: {', '.join(claim['artifact_ids']) or '无'}; {notes}"]
    lines += ["", "## 决策与局限", ""]
    lines.extend(f"- {entry}" for entry in package.get("decisions", []) + package.get("limitations", []))
    lines += ["", "证据路径、指纹及派生关系见 `evidence_index.json`。失败运行不构成负结果。"]
    return "\n".join(lines) + "\n"


def main():
    from report_manifest import file_record, write_manifest

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--artifact-root", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--draft-report", action="store_true", help="Also render a human-readable draft")
    parser.add_argument("--manifest", action="store_true", help="Also write an export file index")
    options = parser.parse_args()
    try:
        package, records = compile_evidence(json.loads(options.request.read_text(encoding="utf-8")),
                                            options.artifact_root)
        options.output_dir.mkdir()
        files = []
        for name, payload in (("claim_evidence.json", package), ("evidence_index.json", records)):
            (options.output_dir / name).write_bytes(json_text(payload).encode("utf-8"))
            files.append(options.output_dir / name)
        if options.draft_report:
            draft = options.output_dir / "research_report.md"
            draft.write_text(report(package), encoding="utf-8")
            files.append(draft)
        if options.manifest:
            manifest_path = options.output_dir / "report_manifest.json"
            write_manifest(manifest_path, files=files, sources=[file_record(options.request)])
            files.append(manifest_path)
        print(json.dumps({"status": "success", "artifacts": [file_record(path) for path in files]}))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"evidence compilation failed: {error}\n")


if __name__ == "__main__":
    main()

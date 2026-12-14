"""Render a final report from independently reviewed evidence."""

import argparse
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "onescience-research-review/scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "onescience-runtime/scripts"))
from task_paths import read_task_state, task_state_path
from compile_evidence import artifact_verifier, index, reproducibility_lines
from verify_review import digest, ids, indexed, reviewed_claims, text


def bound_output(state, workspace, binding, owner, path, sha256):
    step_id = text(binding["step_id"], "step_id")
    attempt = binding["attempt"]
    if type(attempt) is not int or attempt < 1:
        raise ValueError("invalid review or compiler attempt")
    if not any(item.get("step_id") == step_id and item.get("attempt") == attempt
               and item.get("source_skill") == owner and item.get("status") == "success"
               and item.get("result_identity") == "not_a_result" for item in state["observations"]):
        raise ValueError(f"no accepted step observation for {owner}")
    if not path.is_relative_to(workspace) or not any(
        item.get("step_id") == step_id and item.get("attempt") == attempt and item.get("produced_by") == owner
        and item.get("sha256") == sha256 and item.get("path") and (workspace / item["path"]).resolve() == path
        for item in state["artifacts"]
    ):
        raise ValueError(f"input is not bound to an accepted step artifact: {path.name}")


def classify(package, review_result, campaign):
    accepted = set(review_result["review_accepted_ids"])
    validated = ids(campaign.get("validated_claim_ids", []), "validated_claim_ids")
    required = ids(campaign.get("required_claim_ids", []), "required_claim_ids")
    runs = indexed(package["runs"], "id")
    protocol = campaign.get("protocol") or {}
    confirmed, exploratory = [], []
    withheld = dict(review_result["withheld"])
    for claim in package["claims"]:
        identity = claim["id"]
        if identity not in accepted:
            continue
        paired = [runs[claim[role]] for role in ("candidate_run", "baseline_run")]
        if identity not in validated or not all(run["status"] == "completed"
                                               and run["result_identity"] == "research_result" for run in paired):
            withheld[identity] = {"decision": "not_accepted", "reason": "scientific validation incomplete"}
        elif claim["kind"] != "exploratory" and campaign.get("selection_frozen") is True and all(
            run.get("split_role") == "confirmation" and run.get("split_id") == protocol.get("confirmation_split")
            and run.get("protocol_id") == protocol.get("protocol_id") for run in paired
        ):
            confirmed.append(identity)
        elif claim["kind"] == "exploratory" or all(run.get("split_role") == "exploration" for run in paired):
            exploratory.append(identity)
        else:
            withheld[identity] = {"decision": "not_accepted", "reason": "not bound to the frozen confirmation protocol"}
    return {**review_result, "confirmed_ids": confirmed, "exploratory_ids": exploratory,
            "withheld": withheld, "unmet_required_claim_ids": sorted(required - set(confirmed)),
            "scientific_criteria_met": bool(confirmed) and required <= set(confirmed)}


def finalize(state, workspace, package_path, index_path, review_path, artifact_root):
    workspace = workspace.resolve(strict=True)
    package_path, index_path, review_path, artifact_root = (
        path.resolve(strict=True) for path in (package_path, index_path, review_path, artifact_root)
    )
    if not all(path.is_relative_to(workspace) for path in (package_path, index_path, review_path, artifact_root)):
        raise ValueError("review input or artifact root escapes the workspace")
    campaign = state["research_campaign"]
    package_bytes, index_bytes, review_bytes = (path.read_bytes() for path in (package_path, index_path, review_path))
    compiled, dispatched = campaign["evidence_compile"], campaign["review_dispatch"]
    if (compiled["step_id"] == dispatched["step_id"] or dispatched["task_id"] != state["task_id"]
            or dispatched["context_mode"] not in {"native_isolated", "isolated_temporary"}
            or dispatched["evidence_package_sha256"] != digest(package_bytes)):
        raise ValueError("no independent review dispatch for this evidence package")
    bound_output(state, workspace, compiled, "onescience-report-generator", package_path, digest(package_bytes))
    bound_output(state, workspace, compiled, "onescience-report-generator", index_path, digest(index_bytes))
    bound_output(state, workspace, dispatched, "onescience-research-review", review_path, digest(review_bytes))
    package = json.loads(package_bytes)
    summary = reviewed_claims(package_bytes, index_bytes, json.loads(review_bytes), artifact_root)
    validation = campaign if campaign.get("validated_claims_evidence_sha256") == digest(package_bytes) else {
        **campaign, "validated_claim_ids": [],
    }
    return package, {**classify(package, summary, validation), "evidence_package_sha256": digest(package_bytes),
                     "evidence_index_sha256": digest(index_bytes), "review_sha256": digest(review_bytes)}


def final_report(package, summary, verify=None):
    claims = indexed(package["claims"], "id")
    lines = ["# 科研实验报告", "", "## 研究问题", "", package["question"]]
    for title, category in (("关键发现", "confirmed_ids"), ("探索发现（未经独立确认）", "exploratory_ids")):
        lines.extend(("", f"## {title}", ""))
        for identity in summary[category]:
            claim = claims[identity]
            statement = " ".join(claim["statement"].split())
            lines.append(f"- {statement}（`{identity}`；对照 `{claim['candidate_run']}` / `{claim['baseline_run']}`；"
                         f"证据：{', '.join(claim['artifact_ids'])}）")
        if not summary[category]:
            lines.append("无符合本节要求的主张。")
    lines.extend(("", "## 未接受的主张与验证缺口", ""))
    lines.extend(f"- `{identity}`：{item['decision']}；{item['reason']}"
                 + (f"；建议：{item['recommended_check']}" if item.get("recommended_check") else "")
                 for identity, item in summary["withheld"].items())
    lines.extend(f"- 待确认的必需主张：`{identity}`" for identity in summary["unmet_required_claim_ids"])
    lines.extend(("", "## 试验记录", ""))
    for run in package["runs"]:
        lines.append(f"- `{run['id']}`：{run['status']} / {run.get('split_role', 'unknown')}；"
                     f"配置 `{run.get('config_id')}`；原始结果 `{run.get('raw_result_id')}`"
                     + (f"；运行问题：{run['failure_reason']}" if run.get("failure_reason") else ""))
    lines.extend(reproducibility_lines(package, verify))
    lines.extend(("", "## 决策与局限", ""))
    lines.extend(f"- {item}" for item in package.get("decisions", []) + package.get("limitations", []))
    lines.extend(("", f"证据包 SHA256：`{summary['evidence_package_sha256']}`",
                  f"审查回执 SHA256：`{summary['review_sha256']}`"))
    return "\n".join(lines) + "\n"


def main():
    from report_manifest import file_record, write_manifest

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("--review", type=Path, required=True)
    parser.add_argument("--evidence-index", type=Path, required=True)
    parser.add_argument("--artifact-root", type=Path, required=True)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--task-id")
    parser.add_argument("--final-report", type=Path, required=True)
    parser.add_argument("--outcome", type=Path, help="Defaults to <final-report-stem>.outcome.json")
    parser.add_argument("--manifest", type=Path, help="Optional export file index")
    args = parser.parse_args()
    try:
        workspace = args.workspace.resolve(strict=True)
        state_path = task_state_path(workspace, args.task_id)
        path = args.final_report.resolve()
        outcome_path = (args.outcome or path.with_suffix(".outcome.json")).resolve()
        outputs = [path, outcome_path] + ([args.manifest.resolve()] if args.manifest else [])
        if not all(item.is_relative_to(workspace) for item in [state_path, *outputs]):
            raise ValueError("task state or final report escapes the workspace")
        if len(set(outputs)) != len(outputs) or any(item.exists() for item in outputs):
            raise ValueError("report outputs must be distinct new files")
        package, result = finalize(read_task_state(state_path, args.task_id), workspace, args.package,
                                   args.evidence_index, args.review, args.artifact_root)
        verify = None
        if any("reproducibility" in run for run in package["runs"]):
            index_bytes = args.evidence_index.read_bytes()
            if digest(index_bytes) != result["evidence_index_sha256"]:
                raise ValueError("evidence index changed after review validation")
            verify = artifact_verifier(index(json.loads(index_bytes)), args.artifact_root)
        content = final_report(package, result, verify)
        with path.open("x", encoding="utf-8") as stream:
            stream.write(content)
        # The outcome is the sole structured claim classification; the receipt only points to it.
        outcome = {key: value for key, value in result.items()
                   if key != "review_accepted_ids" and (value or key == "scientific_criteria_met")}
        with outcome_path.open("x", encoding="utf-8") as stream:
            json.dump(outcome, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
        files = [path, outcome_path]
        if args.manifest:
            write_manifest(outputs[-1], files=files,
                           sources=[file_record(item) for item in (args.package, args.evidence_index, args.review)])
            files.append(outputs[-1])
        print(json.dumps({"status": "success", "artifacts": [file_record(item) for item in files]}))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"invalid final report request: {error}\n")


if __name__ == "__main__":
    main()



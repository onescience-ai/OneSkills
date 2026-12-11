#!/usr/bin/env python3
"""Prepare training inputs in the selected target environment."""

import argparse
import json
import subprocess
import sys
from pathlib import Path


SCALAR_OPTIONS = {
    "name": "--name", "kind": "--kind", "domain": "--domain",
    "repo_id": "--repo-id", "hf_repo": "--hf-repo", "source_url": "--source-url",
    "source": "--source", "revision": "--revision", "shared_revision": "--shared-revision",
    "source_dir": "--source-dir", "download_name": "--download-name",
    "min_bytes": "--min-bytes", "min_files": "--min-files", "max_repo_bytes": "--max-repo-bytes",
    "candidate_attempts": "--candidate-attempts", "hf_endpoint": "--hf-endpoint",
    "resource_role": "--resource-role",
}
LIST_OPTIONS = {
    "repo_hints": "--repo-hint", "local_aliases": "--local-alias",
    "required_files": "--required-file", "download_files": "--download-file",
    "extra_probe_paths": "--extra-probe-path", "search_query": "--search-query",
    "task_hint": "--task-hint", "shared_roots": "--shared-root",
}
ENABLE_OPTIONS = {
    "allow_git_lfs_fallback": "--allow-git-lfs-fallback", "strict_name": "--strict-name",
    "allow_gated": "--allow-gated", "find_shared": "--find-shared",
}


def prepare(runsite, request, fetch_script, probe_only=False):
    identity = runsite["target_identity"]
    target = runsite["execution_target"]
    if (runsite.get("status") != "success" or target.get("target_identity") != identity
            or not runsite.get("config_sha256")):
        raise ValueError("resource preparation requires a verified Runsite configuration and handoff")
    if identity["kind"] == "local":
        runtime = json.loads(Path(runsite["config_path"]).read_text(encoding="utf-8"))["runtime"]
        if (runtime.get("execution_profile") != runsite["execution_profile"]
                or runtime.get("script", {}).get("work_dir") != target["work_dir"]):
            raise ValueError("local preparation target differs from the Runsite configuration")
    task_dir = target.get("remote_work_dir") or target["work_dir"]
    layout = request.get("artifact_layout") or {}

    manifest, unresolved, results = [], [], []
    for resource in request["provision_spec"]:
        command = [sys.executable, "-B", str(fetch_script), "provision", "--task-run-dir", task_dir]
        role = resource.get("resource_role") or ("raw_data" if resource.get("kind") == "dataset"
                                                else "pretrained_weights")
        destination = resource.get("task_resource_dir") or layout.get(role)
        if destination:
            command.extend(("--task-resource-dir", destination))
        root_key = {"dataset": "ONESCIENCE_DATASETS_DIR", "model": "ONESCIENCE_MODELS_DIR"}.get(resource.get("kind"))
        shared = (runsite.get("shared_roots", {}).get("roots", {}).get(root_key) or {}).get("path")
        if shared and not resource.get("source_dir"):
            command.extend(("--task-shared-root", shared))
        for field, flag in SCALAR_OPTIONS.items():
            if resource.get(field) is not None:
                command.extend((flag, str(resource[field])))
        for field, flag in LIST_OPTIONS.items():
            for value in resource.get(field, []):
                command.extend((flag, value))
        for field, flag in ENABLE_OPTIONS.items():
            if resource.get(field) is True:
                command.append(flag)
        if resource.get("allow_name_search") is False:
            command.append("--no-name-search")
        if probe_only or resource.get("allow_download") is False:
            command.append("--probe-only")
        process = subprocess.run(command, capture_output=True, text=True)
        try:
            result = json.loads(process.stdout)["resource_retrieval_result"]
        except (ValueError, KeyError):
            unresolved.append({"name": resource["name"], "kind": resource["kind"],
                               "reason": "provision_command_failed", "exit_code": process.returncode,
                               "detail": process.stderr.strip()})
            continue
        results.append(result)
        unresolved.extend(result["missing_resources"])
        for entry in result["provisioned_resources"]:
            if entry.get("materialization_required"):
                unresolved.append({"name": entry["name"], "kind": entry["kind"],
                                   "reason": "local_archive_pending", "path": entry["path"]})
                continue
            manifest.append({**entry, "target_path": entry["path"], "target_identity": identity,
                             "documentation": resource.get("documentation")})
    return {"status": "success" if not unresolved else "partial" if manifest else "failed",
            "target_identity": identity, "shared_roots": runsite.get("shared_roots", {}).get("roots", {}),
            "task_run_dir": task_dir,
            "remote_input_manifest": manifest, "unresolved_resources": unresolved, "provision_results": results}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runsite", required=True, type=Path)
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--fetch-script", type=Path,
                        default=Path(__file__).resolve().parents[2] / "onescience-resource-fetch/scripts/fetch_resource.py")
    parser.add_argument("--probe-only", action="store_true")
    args = parser.parse_args()
    result = prepare(json.loads(args.runsite.read_text(encoding="utf-8")),
                     json.loads(args.input.read_text(encoding="utf-8")),
                     args.fetch_script, args.probe_only)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "success" else 1


if __name__ == "__main__":
    raise SystemExit(main())

"""Validate a semantic review against the evidence package and source artifacts."""

import argparse
import hashlib
import json
from pathlib import Path

DECISIONS = {"accept", "narrow", "request_control", "reject", "unreviewable"}

def digest(value):
    return hashlib.sha256(value).hexdigest()


def file_digest(path):
    with path.open("rb") as stream:
        hasher = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            hasher.update(chunk)
    return hasher.hexdigest()


def text(value, field):
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be nonempty text")
    return value


def indexed(rows, key):
    if not isinstance(rows, list):
        raise ValueError(f"expected a list of {key} records")
    result = {text(row[key], key): row for row in rows}
    if len(result) != len(rows):
        raise ValueError(f"duplicate {key}")
    return result


def ids(value, field):
    if not isinstance(value, list):
        raise ValueError(f"{field} must be a list")
    unique = {text(item, field) for item in value}
    if len(unique) != len(value):
        raise ValueError(f"duplicate {field}")
    return unique


def reviewed_claims(package_bytes, index_bytes, review, artifact_root):
    if review["evidence_package_sha256"] != hashlib.sha256(package_bytes).hexdigest():
        raise ValueError("review is not bound to the current evidence package")
    package = json.loads(package_bytes)
    if package["evidence_index_sha256"] != digest(index_bytes):
        raise ValueError("evidence index fingerprint mismatch")
    if "summary" in review:
        text(review["summary"], "summary")
    entries = indexed(json.loads(index_bytes), "id")
    source = indexed(package["claims"], "id")
    runs = indexed(package["runs"], "id")
    decisions = indexed(review["claims"], "claim_id")
    if source.keys() != decisions.keys():
        raise ValueError("review must cover each claim exactly once")
    root = artifact_root.resolve(strict=True)
    verified = set()

    def verify(identity, ancestors):
        if identity in verified:
            return
        if identity in ancestors or identity not in entries or entries[identity].get("verified") is not True:
            raise ValueError(f"review references unverified evidence: {identity}")
        entry = entries[identity]
        relative = Path(entry["path"])
        path = (root / relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(root) or file_digest(path) != entry["sha256"].lower():
            raise ValueError(f"evidence path or fingerprint changed: {identity}")
        for parent in ids(entry.get("derived_from", []), "derived_from"):
            verify(parent, ancestors | {identity})
        verified.add(identity)

    accepted, accepted_withholds = [], {}
    for identity, claim in source.items():
        decision = decisions[identity]
        action = decision["decision"]
        if action not in DECISIONS:
            raise ValueError(f"unknown review decision: {identity}")
        reason = text(decision["reason"], "reason")
        next_check = decision.get("recommended_check")
        if next_check is not None or action in {"narrow", "request_control"}:
            text(next_check, "recommended_check")
        cited = ids(decision["artifact_ids"], "artifact_ids")
        for artifact in cited:
            verify(artifact, set())
        issues = indexed(decision.get("issues", []), "code")
        if any(issue["severity"] not in {"minor", "major", "blocking"} for issue in issues.values()):
            raise ValueError("unknown issue severity")
        if action != "accept":
            accepted_withholds[identity] = {"decision": action, "reason": reason}
            if next_check:
                accepted_withholds[identity]["recommended_check"] = next_check
        elif claim["state"] == "pending_review" and not claim["issues"] and all(
            issue["severity"] == "minor" for issue in issues.values()
        ):
            required = ids(claim["artifact_ids"], "claim artifact_ids")
            for run in (runs[claim["candidate_run"]], runs[claim["baseline_run"]]):
                required.update((run["config_id"], run["raw_result_id"]))
            if not required or not required <= cited:
                raise ValueError(f"review does not cite all required evidence: {identity}")
            accepted.append(identity)
        else:
            accepted_withholds[identity] = {"decision": "not_accepted", "reason": "structural or review issues"}
    return {"review_accepted_ids": accepted, "withheld": accepted_withholds}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=Path)
    parser.add_argument("index", type=Path)
    parser.add_argument("review", type=Path)
    parser.add_argument("artifact_root", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(reviewed_claims(args.package.read_bytes(), args.index.read_bytes(),
                                         json.loads(args.review.read_bytes()), args.artifact_root)))
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"invalid research review: {error}\n")


if __name__ == "__main__":
    main()

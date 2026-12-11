"""Compare verified trial observations at precommitted time or progress checkpoints."""

import argparse
import hashlib
import json
import math
from pathlib import Path


AXES = {"training_seconds", "optimizer_steps", "seen_units"}
MATCH_FIELDS = ("protocol_id", "split_id", "evaluator_id", "seed")


def select(run, spec):
    axis, target, tolerance = (spec[field] for field in ("axis", "target", "tolerance"))
    eligible = [(index, point) for index, point in enumerate(run["points"])
                if abs(point[axis] - target) <= tolerance]
    if not eligible:
        return None
    return min(eligible, key=lambda item: (abs(item[1][axis] - target), item[0]))[1]


def compare(pairs, spec):
    if spec["axis"] not in AXES or spec["direction"] not in {"min", "max"}:
        raise ValueError("invalid comparison axis or metric direction")
    for field in ("target", "tolerance", "minimum_optimizer_steps"):
        value = spec[field]
        if type(value) not in (int, float) or not math.isfinite(value) or value < 0:
            raise ValueError(f"invalid checkpoint value: {field}")
    required = spec.get("required_constraints", [])
    results, seeds, pair_ids = [], set(), set()
    for pair in pairs:
        baseline, candidate = (pair[role] for role in ("baseline", "candidate"))
        row = {"pair_id": pair["pair_id"], "baseline_status": baseline["status"],
               "candidate_status": candidate["status"]}
        if row["pair_id"] in pair_ids:
            raise ValueError("trial pairs must have unique identities")
        pair_ids.add(row["pair_id"])
        results.append(row)
        if baseline["status"] != "completed" or candidate["status"] != "completed":
            row["reason"] = "incomplete_or_failed_run"
            continue
        base_config, candidate_config = (run["configuration"] for run in (baseline, candidate))
        base_effective, candidate_effective = (config["effective_config"] for config in (base_config, candidate_config))
        changed = sorted(key for key in base_effective.keys() | candidate_effective.keys()
                         if key not in base_effective or key not in candidate_effective
                         or base_effective[key] != candidate_effective[key])
        row["changed_configuration_keys"] = changed
        if "allowed_config_changes" in spec and set(changed) - set(spec["allowed_config_changes"]):
            row["reason"] = "unplanned_configuration_difference"
            continue
        match_fields = (*MATCH_FIELDS, *spec.get("controlled_identity_fields", ("dataset_id", "start_id")))
        if (any(base_config[field] != candidate_config[field] for field in match_fields)
                or (spec["axis"] == "training_seconds" and (
                    not baseline.get("hardware_id") or baseline.get("hardware_id") != candidate.get("hardware_id")
                    or not baseline.get("clock_id") or baseline.get("clock_id") != candidate.get("clock_id")
                ))):
            row["reason"] = "comparison_identity_mismatch"
            continue
        spec_metric = spec["metric"]
        baseline_point, candidate_point = (select(run, spec) for run in (baseline, candidate))
        if not all(point and point["optimizer_steps"] >= spec["minimum_optimizer_steps"]
                   and spec_metric in point["metrics"] for point in (baseline_point, candidate_point)):
            row["reason"] = "no_valid_checkpoint"
            continue
        if any(point["constraints"].get(key) is not True
               for point in (baseline_point, candidate_point) for key in required):
            row["reason"] = "scientific_constraint_failed_or_unknown"
            continue
        seed = base_config["seed"]
        if seed in seeds:
            raise ValueError("paired seeds must be unique per comparison")
        seeds.add(seed)
        delta = candidate_point["metrics"][spec_metric] - baseline_point["metrics"][spec_metric]
        if not math.isfinite(delta):
            raise ValueError("metric delta is nonfinite")
        row.update(seed=seed, baseline=baseline_point, candidate=candidate_point,
                   improvement=delta if spec["direction"] == "max" else -delta)
    usable = [row["improvement"] for row in results if "improvement" in row]
    return {"comparison": spec, "total_pairs": len(results), "comparable_pairs": len(usable),
            "excluded_pairs": len(results) - len(usable), "pairs": results,
            "paired_effect_range": [min(usable), max(usable)] if usable else None}


def verified_json(root, reference):
    path = (root / reference["path"]).resolve(strict=True)
    if not path.is_relative_to(root):
        raise ValueError("trial result escapes the approved artifact root")
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != reference["sha256"]:
        raise ValueError("trial result fingerprint changed")
    return json.loads(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("artifact_root", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        request = json.loads(args.request.read_bytes())
        root = args.artifact_root.resolve(strict=True)
        pairs = [{"pair_id": pair["pair_id"], **{role: verified_json(root, pair[role])
                                                for role in ("baseline", "candidate")}}
                 for pair in request["pairs"]]
        text = json.dumps(compare(pairs, request["comparison"]), ensure_ascii=False, indent=2, allow_nan=False)
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(text + "\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"invalid short-trial comparison: {error}\n")


if __name__ == "__main__":
    main()

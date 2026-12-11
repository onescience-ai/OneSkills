#!/usr/bin/env python3
"""Score fixed local scalar predictions while retaining all failed samples."""

import argparse
import csv
import hashlib
import io
import json
import math
from collections import defaultdict
from pathlib import Path


def table(path, expected_hash, field):
    content = path.read_bytes()
    if hashlib.sha256(content).hexdigest() != expected_hash:
        raise ValueError(f"{path.name}: fingerprint mismatch")
    reader = csv.DictReader(io.StringIO(content.decode("utf-8"), newline=""))
    if not {"sample_id", field}.issubset(reader.fieldnames or []):
        raise ValueError(f"{path.name}: missing sample_id or {field}")
    rows = {}
    for row in reader:
        sample_id = row["sample_id"]
        if not sample_id or sample_id in rows or None in row:
            raise ValueError("missing/duplicate sample identity or malformed row")
        rows[sample_id] = row
    return rows


def score(request, samples_path, predictions_path):
    metric = request["metric"]
    if metric not in {"accuracy", "mae", "rmse"} or not request["protocol_id"] or not request["model_id"]:
        raise ValueError("unsupported metric or missing model/protocol identity")
    samples = table(samples_path, request["split_sha256"], "target")
    predictions = table(predictions_path, request["predictions_sha256"], "prediction")
    if not samples or predictions.keys() - samples.keys():
        raise ValueError("empty evaluation split or prediction outside frozen split")
    results, groups = [], defaultdict(list)
    for sample_id, row in samples.items():
        target = row["target"]
        if not target or (metric != "accuracy" and not math.isfinite(float(target))):
            raise ValueError("invalid label in frozen split")
        prediction = predictions.get(sample_id, {}).get("prediction")
        value = None
        if prediction:
            if metric == "accuracy":
                value = float(prediction == target)
            else:
                try:
                    distance = abs(float(prediction) - float(target))
                    value = distance * distance if metric == "rmse" else distance
                    if not math.isfinite(value):
                        value = None
                except ValueError:
                    pass
        group = row.get("group") or "ungrouped"
        groups[group].append(value)
        results.append({"sample_id": sample_id, "group": group, "target": target, "prediction": prediction,
                        "status": "scored" if value is not None else "missing_or_invalid_prediction", "score": value})

    def summarize(values):
        valid = [value for value in values if value is not None]
        mean = math.fsum(value / len(valid) for value in valid) if valid else None
        return {"expected": len(values), "scored": len(valid), "failed": len(values) - len(valid),
                "value_on_scored": math.sqrt(mean) if mean is not None and metric == "rmse" else mean}

    summary = {key: request[key] for key in
               ("protocol_id", "model_id", "metric", "split_sha256", "predictions_sha256")}
    summary.update(scorer="onescience-scalar-v1", overall=summarize([row["score"] for row in results]))
    if any(row.get("group") for row in samples.values()):
        summary["groups"] = {group: summarize(values) for group, values in groups.items()}
    return summary, results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for field in ("request", "samples", "predictions", "output_dir"):
        parser.add_argument(field, type=Path)
    parser.add_argument("--sample-results", action="store_true", help="Export per-sample scores for analysis or audit")
    args = parser.parse_args()
    try:
        manifest, results = score(json.loads(args.request.read_text(encoding="utf-8")), args.samples, args.predictions)
        args.output_dir.mkdir()
        evaluation = {"scope": "fixed_predictions", **manifest}
        if args.sample_results:
            sample_path = args.output_dir / "sample_results.json"
            sample_path.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            evaluation["sample_results_ref"] = {"path": sample_path.name,
                                                "sha256": hashlib.sha256(sample_path.read_bytes()).hexdigest()}
        result_path = args.output_dir / "experiment_evaluation.json"
        result_path.write_text(json.dumps(evaluation, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, ArithmeticError) as error:
        parser.exit(2, f"evaluation failed: {error}\n")


if __name__ == "__main__":
    main()

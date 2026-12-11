"""Materialize approved trial overrides and verify observations from the native runner."""

import argparse
import hashlib
import json
import math
from pathlib import Path


IDENTITY_FIELDS = ("code_id", "dataset_id", "protocol_id", "split_id", "evaluator_id", "seed", "start_id")
PROGRESS_FIELDS = ("training_seconds", "optimizer_steps", "seen_units")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def prepare(spec):
    base, overrides = spec["baseline_config"], spec["overrides"]
    if not isinstance(base, dict) or not isinstance(overrides, dict) or overrides.keys() - base.keys():
        raise ValueError("trial overrides must refer to declared native configuration keys")
    identity = {field: spec[field] for field in IDENTITY_FIELDS}
    if (type(identity["seed"]) is not int or any(not isinstance(identity[field], str) or not identity[field].strip()
                                               for field in IDENTITY_FIELDS if field != "seed")):
        raise ValueError("trial requires a seed and stable code, data, evaluation and initialization identities")
    configuration = {**identity, "effective_config": {**base, **overrides}}
    result = {"configuration": configuration,
              "configuration_fingerprint": hashlib.sha256(canonical(configuration)).hexdigest()}
    if "minimum_progress" in spec:
        result["minimum_progress"] = minimum_progress(spec)
    return result


def number(value):
    return type(value) in (int, float) and math.isfinite(value)


def minimum_progress(spec):
    progress = spec["minimum_progress"]
    if not isinstance(progress, dict) or not progress or any(
        key not in PROGRESS_FIELDS or not number(value) or value <= 0
        or (key != "training_seconds" and type(value) is not int)
        for key, value in progress.items()
    ):
        raise ValueError("minimum_progress requires positive training progress in the declared units")
    return progress


def verify_result(prepared, observed):
    config = prepared["configuration"]
    fingerprint = hashlib.sha256(canonical(config)).hexdigest()
    if fingerprint != prepared["configuration_fingerprint"]:
        raise ValueError("prepared trial fingerprint changed")
    if canonical(observed["configuration"]) != canonical(config):
        raise ValueError("the runner did not use the approved configuration")
    points = observed["points"]
    if observed["status"] != "completed" or not isinstance(points, list) or not points:
        raise ValueError("only completed runs with actual metric observations are comparable")
    previous = dict.fromkeys(PROGRESS_FIELDS, -1)
    for point in points:
        if any(not number(point[field]) or point[field] < max(0, previous[field]) for field in PROGRESS_FIELDS):
            raise ValueError("training time and progress must be finite and monotonic")
        if any(type(point[field]) is not int for field in ("optimizer_steps", "seen_units")):
            raise ValueError("optimizer steps and observed training units must be integers")
        metrics, constraints = point["metrics"], point["constraints"]
        if not isinstance(metrics, dict) or not metrics or not all(map(number, metrics.values())):
            raise ValueError("actual metrics must be finite numbers")
        if not isinstance(constraints, dict) or not all(value is None or type(value) is bool
                                                        for value in constraints.values()):
            raise ValueError("scientific constraints must be pass, fail, or unknown")
        previous = point
    if "minimum_progress" in prepared:
        required = minimum_progress(prepared)
        missing = [f"{key} {previous[key]} < {floor}" for key, floor in required.items() if previous[key] < floor]
        if missing:
            raise ValueError("the run did not reach the approved minimum progress: " + ", ".join(missing))
    if observed.get("peak_memory_bytes") is not None and (
        type(observed["peak_memory_bytes"]) is not int or observed["peak_memory_bytes"] < 0
    ):
        raise ValueError("peak memory must be a non-negative count of bytes")
    return {**observed, "configuration_fingerprint": fingerprint}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--observed", type=Path)
    args = parser.parse_args()
    try:
        request = json.loads(args.input.read_bytes())
        result = verify_result(request, json.loads(args.observed.read_bytes())) if args.observed else prepare(request)
        payload = canonical(result).decode()
        with args.output.open("x", encoding="utf-8") as stream:
            stream.write(payload + "\n")
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(2, f"invalid trial configuration or result: {error}\n")


if __name__ == "__main__":
    main()

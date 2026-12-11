"""Resolve job-local Slurm parameters from supplied facts; never probe or submit."""
import argparse
from decimal import Decimal, InvalidOperation
import json
import math
from pathlib import Path
import re


SIZES = {"nodes", "gpus_per_node", "ntasks_per_node", "cpus_per_task", "memory", "time_limit"}
TOPOLOGY = {"nodes", "gpus_per_node", "ntasks_per_node"}
FIELDS = SIZES | {"partition", "gpu_type"}


def present(value):
    return value is not None and value != ""


def quantity(field, value):
    if field == "memory":
        match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([KMGT]?)(?:I?B)?", str(value).upper())
        if not match or Decimal(match[1]) <= 0:
            raise ValueError("memory requires a positive Slurm quantity")
        # Slurm's unitless --mem is MiB; normalize explicit KB/GB spellings.
        return Decimal(match[1]) * Decimal(1024) ** ({"": 2, "K": 1, "M": 2, "G": 3, "T": 4}[match[2]])
    if field == "time_limit":
        match = re.fullmatch(r"(?:(\d+)-)?(\d+):(\d{2}):(\d{2})", str(value))
        if not match or int(match[3]) > 59 or int(match[4]) > 59:
            raise ValueError("time_limit requires [days-]HH:MM:SS")
        if match[1] is not None and int(match[2]) > 23:
            raise ValueError("day-prefixed hours must be below 24")
        seconds = int(match[1] or 0) * 86400 + int(match[2]) * 3600 + int(match[3]) * 60 + int(match[4])
        if seconds <= 0:
            raise ValueError("time_limit must be finite and positive")
        return seconds
    if isinstance(value, bool) or not isinstance(value, int) or value < (0 if field == "gpus_per_node" else 1):
        raise ValueError(field + " requires a valid integer count")
    return value


def normalize(field, value):
    if field in SIZES:
        quantity(field, value)
    if field == "memory":
        mib = math.ceil(quantity(field, value) / Decimal(1024) ** 2)
        return str(mib // 1024) + "G" if mib % 1024 == 0 else str(mib) + "M"
    if field in {"partition", "gpu_type"} and (not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.:,-]*", value)):
        raise ValueError(field + " requires a single nonempty token")
    return value


def device_quantity(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value <= 0:
        raise ValueError("device_memory_gib requires a finite positive number")
    return value


def target_identity(value):
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("target_identity must be an object")
    required = {"kind"}
    kind = value.get("kind")
    if kind in {"local", "ssh"}:
        required.add("host")
    elif kind == "scnet":
        required |= {"region", "cluster"}
    else:
        raise ValueError("target_identity.kind must be local, ssh or scnet")
    if set(value) - {"kind", "host", "region", "cluster"} or not required <= set(value):
        raise ValueError("target_identity requires the selected host or platform region and cluster")
    if any(not isinstance(item, str) or not item.strip() for item in value.values()):
        raise ValueError("target_identity values must be nonempty strings")
    return value


def resolve(spec):
    if not isinstance(spec, dict):
        raise ValueError("resource input must be an object")
    for field in ("cluster", "resource_requirements", "job_resources", "site_facts", "user_limits"):
        if field in spec and not isinstance(spec[field], dict):
            raise ValueError(field + " must be an object")
    base = spec.get("cluster") or {}
    requirements = spec.get("resource_requirements") or {}
    estimated = requirements.get("slurm", {})
    explicit = spec.get("job_resources") or {}
    raw_defaults = spec.get("default_fields", [])
    if not isinstance(raw_defaults, list) or any(not isinstance(item, str) for item in raw_defaults):
        raise ValueError("default_fields must be a list of field names")
    defaults = set(raw_defaults)
    if not isinstance(estimated, dict):
        raise ValueError("resource_requirements.slurm must be an object")
    for name, fields, allowed in (("cluster", base, FIELDS), ("job_resources", explicit, FIELDS),
                                  ("resource_requirements.slurm", estimated, SIZES),
                                  ("default_fields", defaults, FIELDS)):
        if unexpected := set(fields) - allowed:
            raise ValueError(f"{name} has unsupported fields: {', '.join(sorted(unexpected))}")
    cluster, sources, conflicts = {}, {}, []
    for field in sorted(FIELDS):
        if field == "gpu_type" and present(base.get(field)):
            cluster[field], sources[field] = normalize(field, base[field]), "protected_config"
            if present(explicit.get(field)) and explicit[field] != cluster[field]:
                conflicts.append({"field": field, "reason": "configured_device_type",
                                  "requested": explicit[field], "configured": cluster[field]})
            continue
        candidates = [("job_resources", explicit.get(field))]
        if field not in defaults:
            candidates.append(("protected_config", base.get(field)))
        candidates += [("estimate", estimated.get(field)), ("site_default", base.get(field))]
        for source, value in candidates:
            if present(value):
                cluster[field], sources[field] = normalize(field, value), source
                break
        if present(estimated.get(field)):
            required = quantity(field, estimated[field])
            actual = quantity(field, cluster[field])
            if actual < required or field in TOPOLOGY and actual != required:
                conflicts.append({"field": field, "reason": "estimate_conflicts_with_fixed_request",
                                  "requested": cluster[field], "required": estimated[field]})

    facts = spec.get("site_facts") or {}
    selected = target_identity(spec.get("target_identity"))
    observed = target_identity(facts.get("target_identity"))
    target_facts = (facts.get("scope") in {"target_partition", "target_node", "allocation", "target_process"}
                    and bool(selected) and selected == observed and bool(facts.get("source"))
                    and facts.get("partition") == cluster.get("partition")
                    and (not cluster.get("gpus_per_node") or facts.get("gpu_type") == cluster.get("gpu_type")))
    limits = spec.get("user_limits") or {}
    fact_limits = facts.get("limits", {})
    if not isinstance(fact_limits, dict):
        raise ValueError("site_facts.limits must be an object")
    site_limits = fact_limits if target_facts else {}
    for label, maximums in [("user_limit", limits), ("site_limit", site_limits)]:
        if not isinstance(maximums, dict):
            raise ValueError(label + " must be an object")
        if set(maximums) - SIZES:
            raise ValueError("limits must use job sizing fields")
        for field, maximum in maximums.items():
            if present(maximum):
                upper = quantity(field, maximum)
                if field in cluster and quantity(field, cluster[field]) > upper:
                    conflicts.append({"field": field, "reason": label, "requested": cluster[field], "maximum": maximum})

    device = requirements.get("device_memory_gib")
    pending = []
    if selected is None or observed is not None and observed != selected:
        pending.append("target_identity_unverified")
    if fact_limits and not target_facts:
        pending.append("target_site_limits_unverified")
    if present(device):
        device_quantity(device)
        if cluster.get("gpus_per_node") == 0:
            conflicts.append({"field": "gpus_per_node", "reason": "device_requirement_without_accelerator",
                              "required_device_memory_gib": device})
        capacity = facts.get("device_memory_gib") if target_facts else None
        if not present(capacity):
            pending.append("target_device_memory_unverified")
        elif device > device_quantity(capacity):
            conflicts.append({"field": "device_memory_gib", "reason": "target_device_capacity",
                              "required": device, "available": capacity})

    required_fields = {"partition", "nodes", "ntasks_per_node", "cpus_per_task", "memory", "time_limit", "gpus_per_node"}
    if cluster.get("gpus_per_node", 0) > 0:
        required_fields.add("gpu_type")
    missing = sorted(required_fields - set(cluster))
    return {"status": "conflict" if conflicts else ("incomplete" if missing else "resolved"),
            "job_cluster": cluster, "sources": sources, "device_memory_gib": device,
            "conflicts": conflicts, "missing": missing, "pending_checks": pending,
            "target_identity": selected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True, type=Path)
    args = parser.parse_args()
    try:
        result = resolve(json.loads(args.input.read_text()))
    except (ValueError, TypeError, InvalidOperation, OSError) as exc:
        print(json.dumps({"status": "invalid", "error": str(exc)}, ensure_ascii=False))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "resolved" else 2


if __name__ == "__main__":
    raise SystemExit(main())

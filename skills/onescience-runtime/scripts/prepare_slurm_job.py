"""Select a queue on the bound Slurm site and render the DCU job if requested."""
import argparse
import json
from pathlib import Path
import re
import shlex
import sys

from job_backend import command
from job_resource_guard import attach
from resolve_job_resources import FIELDS, quantity, resolve


def slurm_target(runtime, work_dir):
    profile = runtime["execution_profile"]
    if profile.get("execution_mode") != "slurm" or profile.get("access_mode") not in ("", "ssh"):
        raise ValueError("queue selection requires native local or SSH Slurm")
    if profile["run_site"] == "local":
        return {"work_dir": str(work_dir)}
    ssh = runtime["ssh"]
    return {"host": f"{ssh['user']}@{ssh['hostname']}", "ssh_port": ssh.get("port"),
            "ssh_identity_file": ssh.get("identity_file"),
            "work_dir": ssh["remote_work_dir"]}


def node_rows(output):
    for line in output.splitlines():
        row = dict(re.findall(r"(?:^|\s)([A-Za-z]+)=(\S*)", line))
        if row.get("NodeName"):
            yield row


def accelerator_count(gres, kind):
    count = 0
    for match in re.finditer(r"(?:^|,)(gpu|dcu)(?::([^:,()]+))?:(\d+)(?:\([^)]*\))?", gres):
        resource_kind, model, size = match.groups()
        if resource_kind == "dcu" or (model and re.match(r"hygon|dcu|amd|mi[123]\d\d", model, re.I)):
            resource_kind = "dcu"
        if resource_kind == kind:
            count += int(size)
    return count


def available_nodes(rows, cluster, exclusive):
    cpu_need = cluster["cpus_per_task"] * cluster["ntasks_per_node"]
    memory_need = quantity("memory", cluster["memory"])
    required = cluster["gpus_per_node"]
    kind = cluster.get("gpu_type", "").split(":")[0]
    available = 0
    for row in rows:
        if cluster["partition"] not in row.get("Partitions", "").split(","):
            continue
        state = row.get("State", "").split("+")
        if state not in (["IDLE"], ["MIXED"]) or exclusive and state != ["IDLE"]:
            continue
        values = [row.get(key, "") for key in ("CPUTot", "CPUAlloc", "RealMemory", "AllocMem")]
        if not all(value.isdigit() for value in values):
            continue
        cpus, used_cpu, memory, used_mem = map(int, values)
        if cpus - used_cpu < cpu_need or (memory - used_mem) * 1024**2 < memory_need:
            continue
        if required:
            allocations = row.get("AllocTRES")
            if state == ["MIXED"] and allocations is None:
                continue
            used = dict(field.split("=", 1) for field in (allocations or "").split(",") if "=" in field)
            if kind == "dcu":
                # Some DCU installations report Hygon cards as gpu TRES.
                consumed = used.get("gres/dcu", used.get("gres/gpu", "0"))
            else:
                consumed = used.get("gres/gpu", "0")
            if not consumed.isdigit() or accelerator_count(row.get("Gres", ""), kind) - int(consumed) < required:
                continue
        available += 1
    return available


def resolve_candidate(candidate, request, identity):
    name = candidate["partition"]
    limits = candidate.get("slurm_limits", {})
    base = {key: value for key, value in candidate.items() if key in FIELDS}
    caps = dict(candidate.get("limits", {}))
    if limits.get("max_time"):
        caps["time_limit"] = limits["max_time"]
    facts = {**request.get("site_facts", {}), "scope": "target_partition",
             "target_identity": identity, "source": "Runsite partition candidate",
             "partition": name, "gpu_type": candidate["gpu_type"], "limits": caps}
    if candidate.get("device_memory_gib"):
        facts["device_memory_gib"] = candidate["device_memory_gib"]
    elif request.get("site_facts", {}).get("partition") != name:
        facts.pop("device_memory_gib", None)
    result = resolve({**request, "cluster": base, "target_identity": identity, "site_facts": facts})
    if result["status"] != "resolved":
        return result
    cluster = result["job_cluster"]
    cpus = cluster["cpus_per_task"] * cluster["ntasks_per_node"]
    per_cpu = limits.get("max_mem_per_cpu_mib")
    ceilings = [cap for cap in (limits.get("max_mem_per_node_mib"), per_cpu * cpus if per_cpu else None) if cap]
    if ceilings and quantity("memory", cluster["memory"]) > min(ceilings) * 1024**2:
        result["status"] = "conflict"
        result["conflicts"].append({"field": "memory", "reason": "partition_memory_limit",
                                    "requested": cluster["memory"], "maximum": f"{min(ceilings)}M"})
    return result


def choose(runtime, request, identity, work_dir, selected=None):
    target = slurm_target(runtime, work_dir)
    kind = runtime.get("target", {}).get("accelerator_kind")
    candidates = runtime.get("cluster")
    if not isinstance(candidates, list) or any(not isinstance(row, dict) for row in candidates):
        raise ValueError("runtime.cluster must be an array of Slurm queue objects")
    requested = request.get("job_resources", {}).get("partition")
    if selected and requested and selected != requested:
        raise ValueError("selected queue differs from the requested partition")
    compatible, conflicts = [], []
    for candidate in candidates:
        name = candidate["partition"]
        if (selected or requested) not in (None, name) or (kind and kind != candidate.get("gpu_type")):
            continue
        result = resolve_candidate(candidate, request, identity)
        if result["status"] == "resolved":
            compatible.append(result)
        else:
            conflicts.append({"partition": name, "conflicts": result["conflicts"], "missing": result["missing"]})
    if not compatible:
        return {"status": "conflict", "reason": "no_compatible_slurm_partition", "conflicts": conflicts}

    partitions = command(target, ["sinfo", "--noheader", "--format=%P|%a"])
    reply = command(target, ["scontrol", "-o", "show", "node"])
    if not partitions or partitions.returncode or not reply or reply.returncode:
        return {"status": "partial", "reason": "slurm_availability_unknown"}
    rows = list(node_rows(reply.stdout))
    states = [line.strip().split("|") for line in partitions.stdout.splitlines() if line.strip()]
    if not rows or not states or any(len(row) != 2 for row in states):
        return {"status": "partial", "reason": "slurm_availability_unknown"}
    enabled = {name.rstrip("*") for name, state in states if state == "up"}
    choices = []
    for result in compatible:
        cluster = result["job_cluster"]
        if cluster["partition"] not in enabled:
            continue
        exclusive = (cluster.get("gpu_type") == "dcu")
        slots = available_nodes(rows, cluster, exclusive)
        choice = {**cluster, "available_nodes": slots}
        if slots >= cluster["nodes"] or selected == cluster["partition"]:
            return {**result, "exclusive": exclusive, "selection": choice}
        choices.append(choice)
    if choices:
        return {"status": "partial", "next_action": "choose_slurm_partition", "candidates": choices}
    return {"status": "conflict", "reason": "compatible_slurm_partitions_not_accepting_jobs"}


def render_dcu(script, config, result, entry, arguments):
    runtime = config["runtime"]
    conda = runtime["conda"]
    activation = conda.get("activate_script", "") if conda.get("enabled") else ""
    if conda.get("enabled") and not activation:
        raise ValueError("the bound Conda environment is missing its activation command")
    profile = runtime.get("script") or {}
    entry = entry or profile.get("code_path")
    if not entry:
        raise ValueError("a training entry path is required")
    name = re.sub(r"[^A-Za-z0-9_.-]", "-", profile.get("job_name") or script.parent.name)
    env = runtime.get("shared_roots", {}).get("roots", {})
    values = {f"cluster.{key}": str(value) for key, value in result["job_cluster"].items()}
    values.update({"conda.activate_script": activation, "script.job_name": name,
                   "script.code_path": shlex.join([entry, *arguments])})
    for key in ("ONESCIENCE_DATASETS_DIR", "ONESCIENCE_MODELS_DIR"):
        values[f"env_vars.{key}"] = shlex.quote(env.get(key, {}).get("path") or "")
    template = Path(__file__).resolve().parents[1] / "assets/templates/slurm_dcu.sh"
    text = re.sub(r"\{([a-z_]+\.[A-Za-z_]+)\}", lambda match: values[match[1]], template.read_text())
    script.write_text(text, encoding="utf-8")
    attach(script, result)


def prepare(task_dir, request, selected=None, script=None, entry=None, arguments=()):
    task_dir = task_dir.resolve()
    config_path = task_dir / ".onescience/onescience.json"
    if not config_path.is_file():
        return {"status": "partial", "next_action": "onescience-runsite", "config_path": str(config_path)}
    config = json.loads(config_path.read_text(encoding="utf-8"))
    runtime = config["runtime"]
    if not runtime.get("conda"):
        return {"status": "partial", "next_action": "onescience-installer",
                "installer_reason": "task_environment_binding", "config_path": str(config_path)}
    runsite = Path(__file__).resolve().parents[2] / "onescience-runsite/scripts"
    sys.path.insert(0, str(runsite))
    from auto_runsite import verify_handoff
    receipt_path = config_path.parent / "runsite_result.json"
    if not receipt_path.is_file():
        return {"status": "partial", "next_action": "onescience-runsite", "config_path": str(config_path)}
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    verify_handoff(receipt, task_dir, config_path)
    result = choose(runtime, request, receipt["target_identity"], task_dir, selected)
    if result["status"] == "resolved" and script is not None:
        if result["job_cluster"].get("gpu_type") != "dcu":
            raise ValueError("this renderer requires a DCU queue")
        script = (task_dir / script).resolve()
        if not script.is_relative_to(task_dir):
            raise ValueError("rendered script must be inside the task directory")
        render_dcu(script, config, result, entry, arguments)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--selected-partition")
    parser.add_argument("--script", type=Path)
    parser.add_argument("--entry")
    parser.add_argument("--entry-arg", action="append", default=[])
    args = parser.parse_args()
    try:
        result = prepare(args.task_dir, json.loads(args.input.read_text(encoding="utf-8")),
                         args.selected_partition, args.script, args.entry, args.entry_arg)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result = {"status": "invalid", "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in {"resolved", "partial"} else 2


if __name__ == "__main__":
    sys.exit(main())

"""Resolve execution resources and render the task's bound environment template."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import sys

from job_backend import command
from job_lifecycle import parse_passed_preflight
from job_resource_guard import accelerator_family, attach, verify_attachment
from resolve_job_resources import FIELDS, quantity, resolve
from environment_setup import deferred_input_files, render_overlay_setup, render_startup_guard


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
        resource_kind = accelerator_family(f"{resource_kind}:{model}" if model else resource_kind)
        if resource_kind == kind:
            count += int(size)
    return count


def available_nodes(rows, cluster, exclusive):
    cpu_need = cluster["cpus_per_task"] * cluster["ntasks_per_node"]
    memory_need = quantity("memory", cluster["memory"])
    required = cluster["gpus_per_node"]
    kind = accelerator_family(cluster.get("gpu_type", ""))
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
    # Existing Runsite receipts can encode the node count as an integral float.
    if isinstance(caps.get("nodes"), float) and caps["nodes"].is_integer():
        caps["nodes"] = int(caps["nodes"])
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
        if (selected or requested) not in (None, name) or (kind and kind != accelerator_family(candidate["gpu_type"])):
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
        exclusive = accelerator_family(cluster["gpu_type"]) == "dcu"
        slots = available_nodes(rows, cluster, exclusive)
        choice = {**cluster, "available_nodes": slots}
        if slots >= cluster["nodes"] or selected == cluster["partition"]:
            return {**result, "exclusive": exclusive, "selection": choice}
        choices.append(choice)
    if choices:
        if request.get("autonomous_mode") is True:
            choice = choices[0]
            result = next(row for row in compatible if row["job_cluster"]["partition"] == choice["partition"])
            return {**result, "exclusive": accelerator_family(choice["gpu_type"]) == "dcu", "selection": choice}
        return {"status": "partial", "next_action": "choose_slurm_partition", "candidates": choices}
    return {"status": "conflict", "reason": "compatible_slurm_partitions_not_accepting_jobs"}


def render_script(script, config, result, entry, arguments, *, overlay=None, receipt=None,
                  environment_sha256=None, multinode=False, launch_inputs=None, startup_guard=""):
    runtime = config["runtime"]
    conda = runtime["conda"] if overlay is None else {}
    activation = conda.get("activate_script", "") if conda.get("enabled") else ""
    if conda.get("enabled") and not activation:
        raise ValueError("the bound Conda environment is missing its activation command")
    mode = "overlay" if overlay is not None else "direct"
    target = (receipt or {}).get("execution_target") or {}
    profile = runtime.get("script") or {}
    entry = entry or profile.get("code_path")
    if not entry:
        raise ValueError("a training entry path is required")
    name = re.sub(r"[^A-Za-z0-9_.-]", "-", profile.get("job_name") or script.parent.name)
    env = runtime.get("shared_roots", {}).get("roots", {})
    cluster = result["job_cluster"] if result else None
    backend = f"slurm_{accelerator_family(cluster['gpu_type'])}" if cluster else "local_direct"
    if multinode:
        if backend != "slurm_gpu" or cluster["nodes"] < 2:
            raise ValueError("multinode torchrun requires a multi-node GPU allocation")
        backend = "slurm_gpu_multinode_torchrun"
    python = (runtime.get("overlay") or {}).get("python") if overlay is not None else conda.get("python_executable")
    python = python or "python"
    module_setup = "\n".join(shlex.join(["module", "load", item]) for item in target.get("modules", []))
    work_dir = target.get("work_dir") or profile.get("work_dir") or str(script.parent)
    values = {f"cluster.{key}": str(value) for key, value in (cluster or {}).items()}
    values.update({"conda.activate_script": activation, "script.job_name": name,
                   "script.code_path": shlex.join([entry, *arguments]), "overlay.setup": overlay or "",
                   "script.work_dir": shlex.quote(work_dir), "runtime.python": shlex.quote(python),
                   "runtime.module_setup": "", "backend.module_setup": module_setup,
                   "backend.device_visibility_export": "", "script.startup_guard": startup_guard})
    if mode == "overlay" and backend == "slurm_dcu" and not startup_guard and not result.get("pending_checks"):
        values["script.startup_guard"] = render_startup_guard(python, [], [], "dcu", cluster["gpus_per_node"])
    for key in ("ONESCIENCE_DATASETS_DIR", "ONESCIENCE_MODELS_DIR"):
        values[f"env_vars.{key}"] = shlex.quote(env.get(key, {}).get("path") or "")
    if multinode:
        port = target.get("env_vars", {}).get("MASTER_PORT")
        if port is None or not str(port).isdigit() or not 0 < int(port) < 65536:
            raise ValueError("multinode torchrun requires a verified MASTER_PORT")
        values["env_vars.MASTER_PORT"] = str(port)
        launch = shlex.join([python, "-m", "torch.distributed.run", "--nnodes", str(cluster["nodes"]),
                             "--nproc_per_node", str(cluster["gpus_per_node"]), "--rdzv_backend", "c10d"])
        launch += ' --rdzv_endpoint "$MASTER_ADDR:$MASTER_PORT" ' + values["script.code_path"]
        worker = "\n".join(part for part in (overlay if overlay is not None else "", launch) if part)
        values["script.multinode_launch"] = shlex.join(
            ["srun", f"--ntasks={cluster['nodes']}", "--ntasks-per-node=1", "--kill-on-bad-exit=1",
             "bash", "-lc", worker],
        )
    template_id = f"{mode}/{backend}.sh"
    template = Path(__file__).resolve().parents[1] / "assets/templates" / template_id
    text = re.sub(r"\{([a-z_]+\.[A-Za-z_]+)\}", lambda match: values[match[1]], template.read_text())
    launch_receipt = None
    launch_path = script.with_suffix(script.suffix + ".launch.json")
    if receipt and environment_sha256:
        launch_receipt = {
            "template": template_id, "environment_mode": mode,
            "site_config_sha256": receipt["config_sha256"], "environment_sha256": environment_sha256,
            "environment_selection_sha256": receipt.get("environment_selection_sha256"),
            "template_output_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
            **(launch_inputs or {}),
            "skill_source": {"path": str(Path(__file__).resolve()),
                             "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
        }
        if launch_path.is_file() and script.is_file():
            prior = json.loads(launch_path.read_text(encoding="utf-8"))
            if (all(prior.get(key) == value for key, value in launch_receipt.items())
                    and prior.get("script_sha256") == hashlib.sha256(script.read_bytes()).hexdigest()):
                if result:
                    verify_attachment(script, result)
                return
    script.write_text(text, encoding="utf-8")
    if result:
        attach(script, result, python=python)
    if launch_receipt is not None:
        launch_receipt["script_sha256"] = hashlib.sha256(script.read_bytes()).hexdigest()
        launch_path.write_text(json.dumps(launch_receipt, indent=2) + "\n", encoding="utf-8")


def render_dcu(script, config, result, entry, arguments, overlay=None):
    return render_script(script, config, result, entry, arguments, overlay=overlay)


def prepare(task_dir, request, selected=None, script=None, entry=None, arguments=(), *,
            resolution_path=None, preflight_path=None, hpc_runtime=False):
    task_dir = task_dir.resolve()
    config_path = task_dir / ".onescience/onescience.json"
    if not config_path.is_file():
        return {"status": "partial", "next_action": "onescience-runsite", "config_path": str(config_path)}
    config = json.loads(config_path.read_text(encoding="utf-8"))
    runtime = config["runtime"]
    mode = (runtime.get("environment") or {}).get("mode", "direct")
    field = "overlay" if mode == "overlay" else "conda"
    if hpc_runtime and script is not None:
        raise ValueError("render isolated HPC jobs with hpc_slurm.py")
    if not hpc_runtime and not runtime.get(field):
        return {"status": "partial", "next_action": "onescience-installer",
                "installer_reason": "task_environment_binding", "config_path": str(config_path)}
    runsite = Path(__file__).resolve().parents[2] / "onescience-runsite/scripts"
    sys.path.insert(0, str(runsite))
    from auto_runsite import json_digest, verify_handoff
    receipt_path = config_path.parent / "runsite_result.json"
    if not receipt_path.is_file():
        return {"status": "partial", "next_action": "onescience-runsite", "config_path": str(config_path)}
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    verified = None
    if script is not None and (mode == "overlay" or receipt.get("site_digest_version") == 2):
        installer = runsite.parent.parent / "onescience-installer/scripts"
        if str(installer) not in sys.path:
            sys.path.insert(0, str(installer))
        from task_environment import read_runsite_snapshot, runsite_helpers, verify_environment

        helpers = runsite_helpers()
        snapshot = read_runsite_snapshot(helpers, task_dir, config=config, receipt=receipt)
    else:
        verify_handoff(receipt, task_dir, config_path, config=config)
    resolution_binding = {"site_config_sha256": receipt["config_sha256"],
                          "environment_selection_sha256": receipt.get("environment_selection_sha256"),
                          "request_sha256": json_digest(request)}
    launch_inputs = None
    if resolution_path is not None:
        resolution_path = (task_dir / resolution_path).resolve()
        if not resolution_path.is_relative_to(task_dir):
            raise ValueError("resource resolution must be inside the task directory")
        raw = resolution_path.read_bytes()
        result = json.loads(raw)
        if result.get("binding") != resolution_binding or result.get("status") != "resolved":
            raise ValueError("the resource resolution differs from the current site or request")
        cluster = result["job_cluster"]
        candidates = [row for row in runtime["cluster"] if row["partition"] == cluster["partition"]
                      and row["gpu_type"] == cluster["gpu_type"]]
        if len(candidates) != 1 or selected not in (None, cluster["partition"]):
            raise ValueError("the resource resolution differs from the selected Slurm resource")
        current = resolve_candidate(candidates[0], request, receipt["target_identity"])
        if any(result.get(key) != value for key, value in current.items()):
            raise ValueError("the saved resolution differs from the current configured resource")
        launch_inputs = {"resource_resolution_sha256": hashlib.sha256(raw).hexdigest()}
    elif runtime["execution_profile"].get("execution_mode") != "slurm":
        result = {"status": "resolved"}
    elif runtime["execution_profile"].get("access_mode") in {"mcp", "scnet"}:
        candidates = [candidate for candidate in runtime["cluster"]
                      if candidate["partition"] == (selected or (runtime.get("scnet") or {}).get("partition"))]
        if len(candidates) != 1:
            return {"status": "partial", "reason": "platform_queue_not_bound"}
        result = resolve_candidate(candidates[0], request, receipt["target_identity"])
    else:
        result = choose(runtime, request, receipt["target_identity"], task_dir, selected)
    if result["status"] == "resolved" and "job_cluster" in result:
        result["binding"] = resolution_binding
    if result["status"] == "resolved" and script is not None:
        script = (task_dir / script).resolve()
        if not script.is_relative_to(task_dir):
            raise ValueError("rendered script must be inside the task directory")
        if mode == "overlay" or receipt.get("site_digest_version") == 2:
            verified = verify_environment(helpers, task_dir, runsite_snapshot=snapshot)
        environment_sha256 = verified["binding"][f"{field}_sha256"] if verified else None
        profile = runtime["execution_profile"]
        cluster = result.get("job_cluster") or {}
        native_overlay = (mode == "overlay" and cluster.get("nodes") == 1
                          and profile.get("access_mode") in {"", "ssh"})
        preflight = None
        input_files = []
        if launch_inputs is not None and preflight_path is None:
            raise ValueError("rendering a saved resolution requires the Installer preflight receipt")
        if preflight_path is not None:
            preflight_path = (task_dir / preflight_path).resolve()
            if not preflight_path.is_relative_to(task_dir):
                raise ValueError("Installer preflight must be inside the task directory")
            raw_preflight = preflight_path.read_bytes()
            preflight_sha = hashlib.sha256(raw_preflight).hexdigest()
            preflight = parse_passed_preflight(raw_preflight)
            evidence = preflight.get("environment_evidence", {})
            expected = {"config_sha256": receipt["config_sha256"], "target_identity": receipt["target_identity"]}
            if environment_sha256:
                expected.update(environment_sha256=environment_sha256,
                                environment_selection_sha256=receipt["environment_selection_sha256"])
            if any(evidence.get(key) != value for key, value in expected.items()):
                raise ValueError("Installer preflight does not match the selected site and environment")
            pending = set(result.get("pending_checks", []))
            if pending - {"target_device_memory_unverified"}:
                raise ValueError("Slurm resource resolution has unverified site facts")
            kind = receipt.get("execution_target", {}).get("accelerator_kind")
            input_files = deferred_input_files(preflight)
            startup_allowed = (native_overlay and
                               runtime["environment"]["overlay_profile"].get("defer_compute_checks") is True)
            if input_files and not startup_allowed:
                raise ValueError("deferred input checks require a site-enabled single-node Overlay startup guard")
            if kind in {"dcu", "gpu"} and (
                evidence.get("accelerator_kind") != kind or
                (preflight.get("checks", {}).get("gpu_accessible") != "passed"
                 and not (preflight.get("deferred_device_check") is True
                          and (pending == {"target_device_memory_unverified"} or startup_allowed)))
            ):
                raise ValueError("Installer preflight has no verified device access or renderable device guard")
            launch_inputs = {**(launch_inputs or {}), "preflight_sha256": preflight_sha}
        overlay = None
        startup_guard = ""
        if mode == "overlay":
            binding = runtime["overlay"]
            modules = [item["module"] for item in binding.get("deferred_imports", [])]
            deferred = (preflight or {}).get("deferred_imports", []) if (preflight or {}).get("deferred_lib_checks") else []
            if (preflight or {}).get("deferred_lib_checks") is True and not deferred:
                raise ValueError("deferred library checks require the affected Python modules")
            modules = list(dict.fromkeys([*modules, *(item["module"] for item in deferred)]))
            if native_overlay:
                kind = accelerator_family(cluster["gpu_type"])
                device_deferred = (preflight or {}).get("deferred_device_check") is True
                check_device = (not result.get("pending_checks") and kind in {"dcu", "gpu"}
                                and (kind == "dcu" or device_deferred))
                startup_guard = render_startup_guard(binding["python"], modules, input_files,
                                                     kind if check_device else None, cluster["gpus_per_node"],
                                                     verify_python=True)
            overlay = render_overlay_setup(runtime, verified["execution_target"], check_python=not startup_guard,
                                           deferred_modules=[] if startup_guard else modules)
            if preflight and (startup_guard or deferred):
                launch_inputs = {**launch_inputs, "startup_guard_preflight_sha256": preflight_sha}
        render_script(script, config, result if "job_cluster" in result else None, entry, arguments,
                      overlay=overlay, receipt=receipt, environment_sha256=environment_sha256,
                      multinode=request.get("launch_mode") == "torchrun", launch_inputs=launch_inputs,
                      startup_guard=startup_guard)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task-dir", type=Path, required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--selected-partition")
    parser.add_argument("--script", type=Path)
    parser.add_argument("--resolution", type=Path, help="Reuse the resolved resources without another queue query")
    parser.add_argument("--preflight-receipt", type=Path)
    parser.add_argument("--hpc-runtime", action="store_true", help="resolve resources for the isolated HPC launcher")
    parser.add_argument("--entry")
    parser.add_argument("--entry-arg", action="append", default=[])
    args = parser.parse_args()
    try:
        result = prepare(args.task_dir, json.loads(args.input.read_text(encoding="utf-8")),
                         args.selected_partition, args.script, args.entry, args.entry_arg,
                         resolution_path=args.resolution, preflight_path=args.preflight_receipt, hpc_runtime=args.hpc_runtime)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        result = {"status": "invalid", "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] in {"resolved", "partial"} else 2


if __name__ == "__main__":
    sys.exit(main())

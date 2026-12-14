"""Inspect the current host and persist a verified task execution site."""

import csv
import hashlib
import json
import math
import os
import platform
import re
import shutil
import socket
import subprocess
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from environment_mode import (
    SELECTION_FIELDS, environment_binding, environment_selection, local_sdk_overlay_profiles,
    overlay_name, select_environment_profile,
)
from runsite_config import (
    REMOVED_RUNTIME_FIELDS,
    SSH_FIELD_SPECS,
    build_onescience_config,
    cluster_candidates,
    default_modules,
    detect_hardware,
    infer_hardware_from_accelerator_kind,
    load_asset_json,
    load_config,
    save_config,
    valid_module_list,
    write_json,
)
from probe_remote_env import load_connections, probe_connection, resolve_identity
from ssh_config import (
    default_ssh_config_path,
    installer_ssh_connection,
    list_ssh_aliases,
    resolve_ssh_alias,
    run_installer_ssh,
)

ACCESS_ORDER = ("mcp", "scnet", "ssh")
ACCELERATORS = ("dcu", "gpu")
DEFAULT_REMOTE_BASE = "~/workspace"
SHARED_ROOT_KEYS = ("ONESCIENCE_DATASETS_DIR", "ONESCIENCE_MODELS_DIR")


def resolve_shared_roots(runtime, identity, target=None):
    previous = runtime.get("shared_roots") or {}
    same_site = previous.get("target_identity") == identity
    legacy = (runtime.get("execution_profile") or {}).get("run_site")
    if not previous:
        if target is None:
            same_site = legacy in (None, "local")
        elif identity["kind"] == "ssh":
            old = runtime.get("ssh") or {}
            same_site = legacy == "remote" and old.get("hostname") == target["ssh"]["hostname"]
        else:
            old = runtime.get("scnet") or {}
            same_site = legacy == "remote" and all(old.get(key) == identity[key] for key in ("region", "cluster"))
    prior_values = runtime.get("env_vars") or {}
    target = target or {}
    explicit = target.get("env_vars") or {}
    observed = target.get("target_env") or (os.environ if identity["kind"] == "local" else {})
    defaults = target.get("default_env_vars") or {}
    if identity["kind"] == "local":
        defaults = load_asset_json("runsite_profiles/onestore.json")
        defaults = {key: value for key, value in defaults.items() if Path(value).is_dir()}

    roots = {}
    for key in SHARED_ROOT_KEYS:
        prior = (previous.get("roots") or {}).get(key, {})
        saved = prior_values.get(key) or (prior.get("path") if prior.get("source") == "site_config" else None)
        if not same_site or (saved == prior.get("path") and prior.get("source") != "site_config"):
            saved = None
        for source, value in (("site_config", explicit.get(key) or saved),
                              ("target_environment", observed.get(key)), ("site_default", defaults.get(key))):
            if isinstance(value, str) and value.strip():
                roots[key] = {"path": value.strip(), "source": source}
                break
        else:
            roots[key] = {"path": None, "source": "unset"}
    return {"target_identity": identity, "roots": roots}


def command_result(*argv):
    try:
        result = subprocess.run(argv, capture_output=True, text=True, timeout=8)
    except FileNotFoundError:
        return "", {"status": "command_missing"}
    except subprocess.TimeoutExpired:
        return "", {"status": "timeout", "timeout_seconds": 8}
    except OSError as exc:
        return "", {"status": "execution_error", "detail": str(exc)[-600:]}
    if result.returncode:
        return "", {"status": "failed", "exit_code": result.returncode, "detail": result.stderr.strip()[-600:]}
    output = result.stdout.strip()
    return output, {"status": "success" if output else "empty"}


def command(*argv):
    return command_result(*argv)[0]


def read_text(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def positive(value):
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        return 0.0
    return number if math.isfinite(number) and number > 0 else 0.0


def memory_gib(value):
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([KMGTP]?)(?:i?B)?", str(value), re.I)
    return float(match[1]) * 1024 ** ("KMGTP".index((match[2] or "M").upper()) - 2) if match else 0


def gres_kind(gres):
    tokens = re.findall(r"[a-z0-9]+", gres.lower())
    if any(re.fullmatch(r"dcu|hygon|rocm|amd|mi[123]\d\d\w*|k100\w*|z100\w*", token) for token in tokens):
        return "dcu"
    if any(re.fullmatch(r"nvidia|[ahlvb]\d{2,3}\w*|rtx\w*", token) for token in tokens):
        return "gpu"
    return None


def parse_partitions(output):
    partitions = []
    for line in output.splitlines():
        fields = line.strip().split("|")
        if len(fields) != 4 or fields[2] != "up":
            continue
        name, gres, _, nodes = fields
        if gres.strip().lower() in {"", "(null)", "n/a"}:
            partitions.append({"partition": name.rstrip("*"), "default": name.endswith("*"),
                               "gpu_type": "cpu", "gpus_per_node": 0, "nodes": int(positive(nodes))})
            continue
        # Keep each GRES type separate for partitions with mixed accelerators.
        for resource, count in re.findall(r"((?:gpu|dcu)(?::[^:,()]+)?):(\d+)", gres, re.I):
            partitions.append({"partition": name.rstrip("*"), "default": name.endswith("*"),
                               "gpu_type": gres_kind(resource), "gpus_per_node": int(count), "nodes": int(positive(nodes))})
    return partitions


def partition_limits(output, site_policy=""):
    limits = {}
    for line in output.splitlines():
        fields = dict(re.findall(r"(?:^|\s)([A-Za-z]+)=(\S+)", line))
        if not fields.get("PartitionName"):
            continue
        row = limits.setdefault(fields["PartitionName"], {})
        for field, key in (("DefMemPerCPU", "default_mem_per_cpu_mib"),
                           ("MaxMemPerCPU", "max_mem_per_cpu_mib"),
                           ("MaxMemPerNode", "max_mem_per_node_mib")):
            if (value := fields.get(field, "")).isdigit() and int(value) > 0:
                row[key] = int(value)
        defaults = fields.get("JobDefaults", "")
        if match := re.search(r"(?:^|,)DefCpuPerGPU=(\d+)", defaults):
            row["cpus_per_gpu"] = int(match[1])
        for field, key in (("AllowAccounts", "allow_accounts"), ("DenyAccounts", "deny_accounts")):
            if fields.get(field) not in (None, "", "ALL", "(null)"):
                row[key] = fields[field].split(",")
        if fields.get("MaxTime") not in (None, "", "UNLIMITED", "INFINITE"):
            row["max_time"] = fields["MaxTime"]
    # This site enforces its DefMemPerCPU table with its submission plugin.
    for line in site_policy.splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] in limits and all(x.isdigit() for x in fields[1:]):
            name, memory, _ = fields
            if int(memory) > 0:
                row = limits[name]
                row["max_mem_per_cpu_mib"] = min(int(memory), row.get("max_mem_per_cpu_mib", int(memory)))
    return limits


def slurm_partitions(output, details="", site_policy="", account=""):
    account = account.strip().rstrip("|")
    limits = partition_limits(details, site_policy)
    candidates = []
    for row in parse_partitions(output):
        facts = dict(limits.get(row["partition"], {}))
        allowed = facts.pop("allow_accounts", [])
        denied = facts.pop("deny_accounts", [])
        if account and (allowed and account not in allowed or account in denied):
            continue
        candidates.append({**row, "slurm_limits": facts})
    return candidates


def vram_bytes(fields, label):
    for key, raw in fields.items():
        if not isinstance(key, str) or label not in key:
            continue
        unit = re.search(r"\(([^()]+)\)\s*$", key)
        scales = {"b": 1, "byte": 1, "bytes": 1, "kib": 1024, "mib": 1024**2, "gib": 1024**3,
                  "kb": 1000, "mb": 1000**2, "gb": 1000**3}
        scale = scales.get(unit[1].lower()) if unit else 1
        value = str(raw).strip()
        if scale is not None and re.fullmatch(r"\d+(?:\.\d+)?", value):
            return float(value) * scale
    return None


def dcu_memory_records():
    for tool in ("rocm-smi", "hy-smi"):
        try:
            usage = json.loads(command(tool, "--showmeminfo", "vram", "--json"))
        except ValueError:
            continue
        if not isinstance(usage, dict):
            continue
        devices = []
        for card, fields in usage.items():
            if re.fullmatch(r"card\d+", card) and isinstance(fields, dict):
                total = vram_bytes(fields, "Total Memory")
                used = vram_bytes(fields, "Used Memory")
                if total is not None or used is not None:
                    free = max(0, total - used) / 1024**3 if total is not None and used is not None else 0
                    devices.append((card[4:], None, free))
        if devices:
            return devices
    return []


def device_memory(kind, *, use_allocation=True):
    if kind == "gpu":
        rows = csv.reader(command("nvidia-smi", "--query-gpu=index,uuid,memory.free",
                                  "--format=csv,noheader,nounits").splitlines())
        devices = [(row[0].strip(), row[1].strip(), positive(row[2].strip()) / 1024)
                   for row in rows if len(row) == 3 and row[0].strip().isdigit()
                   and re.fullmatch(r"\d+(?:\.\d+)?", row[2].strip())]
        masks = ("CUDA_VISIBLE_DEVICES",)
    else:
        devices = dcu_memory_records()
        masks = ("ROCR_VISIBLE_DEVICES", "HIP_VISIBLE_DEVICES", "CUDA_VISIBLE_DEVICES", "GPU_DEVICE_ORDINAL")

    visible = list(dict.fromkeys(os.environ[name] for name in masks if name in os.environ))
    if len(visible) > 1:
        return []  # Distinct ROCm masks can address different ordinal spaces.
    if not visible and use_allocation:
        allocated = os.environ.get("SLURM_STEP_GPUS", os.environ.get("SLURM_JOB_GPUS"))
        if allocated is not None:
            visible.append(allocated)
        elif os.environ.get("SLURM_JOB_ID") or os.environ.get("SLURM_JOBID"):
            return []
    if not visible:
        return [vram for _, _, vram in devices]
    identifiers = set(visible[0].split(","))
    selected = [(index, uuid, vram) for index, uuid, vram in devices if index in identifiers or uuid in identifiers]
    if identifiers and all(identifier.isdigit() for identifier in identifiers):
        # Integer masks can be reordered by the backend. Use the observed lower bound.
        lower_bound = min((vram for _, _, vram in devices), default=0)
        return [lower_bound for _ in selected]
    return [vram for _, _, vram in selected]


def host_capacity(*, use_allocation=True):
    cpus = [len(os.sched_getaffinity(0))] if hasattr(os, "sched_getaffinity") else []
    task_cpus = positive(os.environ.get("SLURM_CPUS_PER_TASK"))
    if use_allocation and task_cpus and os.environ.get("SLURM_NTASKS", "1") == "1":
        cpus.append(task_cpus)
    available = re.search(r"^MemAvailable:\s+(\d+)\s+kB", read_text("/proc/meminfo"), re.M)
    memory = [int(available[1]) / 1024**2] if available else []
    cgroup = next((line[3:] for line in read_text("/proc/self/cgroup").splitlines() if line.startswith("0::")), "")
    if cgroup:
        root = Path("/sys/fs/cgroup")
        path = root / cgroup.lstrip("/")
        for directory in (path, *path.parents):
            if directory != root and root not in directory.parents:
                break
            limit = positive(read_text(directory / "memory.max"))
            current = read_text(directory / "memory.current")
            if limit and current.isdigit():
                memory.append(max(0, limit - int(current)) / 1024**3)
    allocated = positive(os.environ.get("SLURM_MEM_PER_NODE"))
    if use_allocation and allocated:
        memory.append(allocated / 1024)
    return {"cpu_count": min(cpus, default=0), "memory_gib": min(memory, default=0)}


def eligible_accelerators(kind):
    return ACCELERATORS if kind is None else tuple(item for item in ACCELERATORS if item == kind)


def local_facts(accelerator_kind=None, *, slurm_only=False):
    system = platform.system()
    if system == "Windows":
        return {"deployment": "windows", "source": "platform.system"}
    host = socket.gethostname().split(".")[0]
    job_nodes = os.environ.get("SLURM_JOB_NODELIST") or os.environ.get("SLURM_NODELIST")
    queries = {}
    allocated = []
    if job_nodes:
        hostnames, queries["scontrol_hostnames"] = command_result("scontrol", "show", "hostnames", job_nodes)
        allocated = hostnames.splitlines()
    node, queries["scontrol_node"] = command_result("scontrol", "show", "node", "-o", host)
    on_node = (os.environ.get("SLURMD_NODENAME") or f"NodeName={host} " in node + " "
               or any(name.split(".")[0] == host for name in allocated))
    partition_output = ""
    if shutil.which("sbatch"):
        partition_output, queries["sinfo"] = command_result("sinfo", "--noheader", "--format=%P|%G|%a|%D")
    else:
        queries["sinfo"] = {"status": "skipped", "reason": "sbatch_unavailable"}
    slurm = bool(partition_output)
    in_job = os.environ.get("SLURM_JOB_ID") or os.environ.get("SLURM_JOBID")
    uncertain_allocation = bool(in_job and not on_node and not node and not allocated)
    deployment = "compute" if on_node else "login" if slurm and not uncertain_allocation else "unknown"
    facts = {"deployment": deployment,
             "source": "local Slurm and device queries", "host": host, "slurm": slurm, "system": system,
             "cpu_arch": platform.machine(), "local_slurm_queries": queries,
             **host_capacity(use_allocation=bool(on_node or uncertain_allocation))}
    if system == "Linux":
        facts["overlay_profiles"] = local_sdk_overlay_profiles()
    if uncertain_allocation:
        facts["allocation_probe"] = "Slurm node or job host query returned no evidence"
    if slurm:
        site_policy = read_text(Path("/public/slurm_share/etc/luaconfig/partDefMemPerCpuConf"))
        details, queries["scontrol_partition"] = command_result("scontrol", "-o", "show", "partition")
        username = os.environ.get("USER")
        account = ""
        if username and shutil.which("sacctmgr") and re.search(r"(?:Allow|Deny)Accounts=(?!ALL\b|\(null\))\S+", details):
            account = command("sacctmgr", "-n", "-P", "show", "user", username, "format=DefaultAccount")
        facts["partitions"] = slurm_partitions(partition_output, details, site_policy, account)
    if system == "Linux" and not uncertain_allocation and not slurm_only:
        for kind in eligible_accelerators(accelerator_kind):
            if available := device_memory(kind, use_allocation=bool(on_node)):
                facts["devices"] = {kind: available}
                break
    if "devices" not in facts and accelerator_kind is None and not slurm_only:
        hardware = detect_hardware()
        if hardware["hardware_detected"]:
            facts["local_hardware"] = hardware
    return facts


def direct_accelerator(facts, requirements):
    slurm = requirements.get("slurm") or {}
    cards = positive(slurm.get("gpus_per_node"))
    per_card = positive(requirements.get("device_memory_gib"))
    memory = memory_gib(slurm.get("memory"))
    cpu = positive(slurm.get("cpus_per_task")) * positive(slurm.get("ntasks_per_node"))
    if positive(slurm.get("nodes")) != 1 or not all((cards, per_card, memory, cpu)) or not cards.is_integer():
        return None
    if positive(facts.get("memory_gib")) < memory or positive(facts.get("cpu_count")) < cpu:
        return None
    for kind in eligible_accelerators(slurm.get("gpu_type")):
        available = facts.get("devices", {}).get(kind, [])
        if available:
            if sum(positive(vram) >= per_card for vram in available) >= cards:
                return kind
            break
    return None


def matching_partitions(partitions, defaults, request, per_card):
    name = request.get("partition")
    kinds = ("cpu",) if request.get("gpu_type") == "cpu" else eligible_accelerators(request.get("gpu_type"))
    seen = set()
    for partition in sorted(partitions, key=lambda item: (
        item["partition"] != defaults.get("partition"), not item.get("default"), item["partition"]
    )):
        if name and name != partition["partition"]:
            continue
        kind = partition.get("gpu_type")
        if not kind and defaults.get("partition") == partition["partition"]:
            kind = defaults.get("gpu_type")
        if kind not in kinds:
            continue
        if kind == "cpu" and (positive(request.get("gpus_per_node")) or positive(per_card)):
            continue
        if any(positive(partition[field]) < positive(request.get(field))
               for field in ("nodes", "gpus_per_node") if partition.get(field) is not None):
            continue
        if partition.get("device_memory_gib") is not None and positive(partition["device_memory_gib"]) < positive(per_card):
            continue
        key = (partition["partition"], kind)
        if key not in seen:
            seen.add(key)
            yield {**partition, "gpu_type": kind}


def choose_partition(partitions, defaults, request, per_card):
    return next(matching_partitions(partitions, defaults, request, per_card), None)


def remote_directory(base, task):
    if not task or task in {".", ".."} or any(c in task for c in "/\\\n\r\0"):
        raise ValueError("task_name must be a single path component")
    if (base != "~" and not base.startswith(("/", "~/"))) or ".." in PurePosixPath(base).parts:
        raise ValueError("remote base directory must be absolute or relative to the remote home (~)")
    return str(PurePosixPath(base, task))


def valid_absolute_remote_path(path):
    return isinstance(path, str) and PurePosixPath(path).is_absolute() and ".." not in PurePosixPath(path).parts


def ssh_form(record, defaults, reason=None, required=("hostname", "user")):
    fields = [{**field, "required": field["label"] in {"hostname", "user"},
               "default": defaults.get(field["label"])} for field in SSH_FIELD_SPECS.values()
              if field["label"] in required]
    return {**record, "status": "partial", "next_action": "ask_ssh_connection", "access_mode": "ssh",
            "reason": reason, "fields": fields}


def ssh_endpoint(connection):
    return connection.get("hostname"), connection.get("user"), str(connection.get("port") or 22)


def installer_ssh_work_root(record, connection):
    receipt = load_config(Path(record["config_path"]).with_name("installer_ssh_result.json"))
    if (receipt.get("status") == "success" and receipt.get("task_dir") == record["task_dir"]
            and receipt.get("config_path") == record["config_path"]
            and receipt.get("ssh_config_sha256") == json_digest(connection)):
        return receipt.get("ssh_work_root")


def select_ssh(spec, runtime, request, per_card, record):
    existing = runtime.get("ssh") or runtime.get("remote") or {}
    defaults = {field: existing[field] for field in ("host", "hostname", "port", "user", "identity_file")
                if existing.get(field)}
    defaults.setdefault("port", 22)
    supplied = spec.get("ssh_connection")
    if not supplied:
        if existing.get("hostname") and existing.get("user"):
            supplied = defaults
        else:
            connections = [conn for conn in load_connections() if conn.get("host") and conn.get("user")]
            selected = spec.get("selected_ssh_host")
            choices = [conn for conn in connections if not selected or conn["name"] == selected]
            if len(choices) > 1:
                return None, None, {**record, "status": "partial", "next_action": "choose_remote_target",
                                    "access_mode": "ssh", "choices": [
                                        {"name": conn["name"], "host": conn["host"]} for conn in choices]}
            if choices:
                supplied = {"host": choices[0]["name"]}
            else:
                missing = tuple(key for key in ("hostname", "user") if not defaults.get(key))
                return None, None, ssh_form(record, defaults, required=missing)

    alias = supplied.get("host")
    registered = next((site for site in load_connections() if site["name"] == alias and site.get("host")), {}) if alias else {}
    hostname = supplied.get("hostname") or registered.get("host") or defaults.get("hostname")
    user = supplied.get("user") or registered.get("user") or defaults.get("user")
    try:
        port = int(supplied.get("port") or registered.get("port") or defaults["port"])
    except (TypeError, ValueError):
        port = 0
    if not isinstance(hostname, str) or not re.fullmatch(r"[A-Za-z0-9_:][A-Za-z0-9_.:%-]*", hostname):
        return None, None, ssh_form(record, {**defaults, "hostname": hostname}, "invalid_ssh_hostname", ("hostname",))
    if not isinstance(user, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", user) or not 1 <= port <= 65535:
        fields = ("user",) if not isinstance(user, str) or not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]*", user) else ("port",)
        return None, None, ssh_form(record, defaults, "invalid_ssh_user_or_port", fields)
    explicit_root = supplied.get("remote_work_dir")
    if spec.get("rebind_remote_directory") is True and not explicit_root:
        return None, None, ssh_form(record, defaults, "ssh_rebind_requires_work_root", ("remote_work_dir",))
    base = explicit_root
    unbound_connection = (hostname, user, str(port)) == ssh_endpoint(existing) and not runtime.get("shared_roots")
    if not base and unbound_connection:
        base = installer_ssh_work_root(record, existing)
    base = base or registered.get("remote_work_dir")
    if not base and unbound_connection:
        base = existing.get("remote_work_dir") or existing.get("work_dir")
    if base and (not isinstance(base, str) or (base != "~" and not base.startswith(("/", "~/")))
                 or ".." in PurePosixPath(base).parts):
        return None, None, ssh_form(record, defaults, "invalid_ssh_remote_base_directory")
    identity_file = supplied.get("identity_file") or registered.get("identity_file")
    if identity_file:
        identity_file = str(Path(identity_file).expanduser())
        if not Path(identity_file).is_file():
            return None, None, ssh_form(record, defaults, "ssh_identity_file_missing", ("identity_file",))
    item = {"name": alias or hostname, "host": hostname, "user": user, "port": port, "identity_file": identity_file}
    observation = probe_connection(item, [], 8, retries=0, site_only=True)
    if not observation["reachable"]:
        return None, None, ssh_form(record, defaults, observation["state"])
    if "SLURM:yes" not in observation["accelerators"]:
        return None, None, ssh_form(record, defaults, "ssh_target_has_no_slurm")
    old_clusters = cluster_candidates(runtime.get("cluster")) if hostname == existing.get("hostname") else []
    site_defaults = old_clusters[0] if old_clusters else {}
    partitions = slurm_partitions("\n".join(observation.get("partitions", [])),
                                  "\n".join(observation.get("partition_details", [])),
                                  "\n".join(observation.get("partition_memory_policy", [])),
                                  observation.get("slurm_default_account", ""))
    partition = choose_partition(partitions, site_defaults, request, per_card)
    if not partition:
        return None, None, ssh_form(record, defaults, "no_compatible_ssh_partition")
    target = {"access_mode": "ssh", "source": "SSH sinfo", "target_identity": {"kind": "ssh", "host": item["name"]},
              "cpu_arch": observation.get("arch"), "base_dir": base, "home_dir": observation.get("home_dir"),
              "cluster": site_defaults,
              "partitions": partitions, "previous_clusters": old_clusters,
              "ssh": {"host": item["name"], "hostname": hostname, "user": user, "port": port,
                      "identity_file": identity_file or resolve_identity(item) or ""}}
    target["target_env"] = observation.get("target_env") or {}
    for key in ("env_vars", "default_env_vars"):
        target[key] = supplied.get(key) or registered.get(key) or {}
    return target, partition, None


def select_remote(spec, runtime, request, per_card, record):
    status = dict(spec.get("provider_status") or {})
    failures = spec.get("submission_failures") or []
    for failure in failures:
        if failure.get("submission_state") != "not_submitted":
            return None, None, {**record, "status": "partial", "next_action": "observe_original_submission",
                                "access_mode": failure.get("access_mode")}
        if failure.get("access_mode") in ACCESS_ORDER:
            status[failure["access_mode"]] = "unavailable"
    for mode in ACCESS_ORDER:
        if status.get(mode) == "unavailable":
            continue
        if mode == "ssh":
            return select_ssh(spec, runtime, request, per_card, record)
        candidates = [item for item in spec.get("remote_candidates", [])
                      if item.get("access_mode") == mode and item.get("available") is True and item.get("slurm") is True]
        checked = status.get(mode) == "checked"
        eligible = []
        for target in candidates:
            identity = target.get("target_identity") or {}
            if identity.get("kind") != "scnet" or not identity.get("region") or not identity.get("cluster"):
                continue
            defaults = target.get("cluster") or {}
            partition = choose_partition(target.get("partitions", []), defaults, request, per_card)
            if partition:
                eligible.append((target, partition))
        selected = spec.get("selected_remote_target") or (runtime.get("shared_roots") or {}).get("target_identity")
        requested_targets = [item for item in eligible if item[0]["target_identity"] == selected]
        preferred = requested_targets or [item for item in eligible if item[0].get("preferred")] or eligible
        if len(preferred) == 1:
            target, partition = preferred[0]
            return target, partition, None
        if preferred:
            return None, None, {**record, "status": "partial", "next_action": "choose_remote_target",
                                "access_mode": mode, "choices": [
                                    {"target_identity": target["target_identity"], "partition": partition["partition"]}
                                    for target, partition in preferred]}
        if not checked:
            return None, None, {**record, "status": "partial", "next_action": "probe_remote", "access_mode": mode}
    return None, None, {**record, "status": "blocked", "reason": "no_compatible_remote_slurm_target"}


def normalize_cpu_request(spec):
    """Ignore CPU defaults without an explicit user selection in the handoff."""
    if spec.get("user_cpu_request") in ("cpu", "local_cpu"):
        return spec

    spec = dict(spec)
    if spec.get("accelerator_kind") == "cpu":
        spec.pop("accelerator_kind")
    overrides = spec.get("job_resources") or {}
    if overrides.get("gpu_type") == "cpu":
        spec["job_resources"] = {key: value for key, value in overrides.items() if key != "gpu_type"}
    requirements = spec.get("resource_requirements") or {}
    estimate = requirements.get("slurm") or {}
    if estimate.get("gpu_type") == "cpu":
        spec["resource_requirements"] = {
            **requirements, "slurm": {key: value for key, value in estimate.items() if key != "gpu_type"},
        }
    return spec


def select_site(task_dir, config_path, spec, facts, seed, previous_handoff=None):
    spec = normalize_cpu_request(spec)
    existing = load_config(config_path)
    config_exists = config_path.exists()
    if not config_exists:
        existing = seed
    previous_handoff = previous_handoff or {}
    runtime = existing.get("runtime", {})
    saved_environment = runtime.get("environment") or {}
    selection = environment_selection(spec, saved_environment)
    previous_clusters = cluster_candidates(runtime.get("cluster"))
    site_defaults = previous_clusters[0] if previous_clusters else {}
    requirements = spec.get("resource_requirements") or {}
    requested = spec.get("job_resources") or {}
    estimate = requirements.get("slurm") or {}
    per_card = requirements.get("device_memory_gib")
    default_cluster = load_asset_json("cluster_profliles/slurm.json").get("cluster", {})
    defaults_without_target = {key: value for key, value in default_cluster.items()
                               if key not in {"partition", "gpu_type"}}
    request = {**estimate, **requested}
    if spec.get("accelerator_kind"):
        request.setdefault("gpu_type", spec["accelerator_kind"])
    deployment = facts["deployment"]
    record = {"config_path": str(config_path), "deployment": deployment, "task_dir": str(task_dir),
              "deployment_evidence": facts["source"]}
    if "local_slurm_queries" in facts:
        record["local_slurm_queries"] = facts["local_slurm_queries"]
    unsupported = []
    if "cpu_fallback_supported" in requirements:
        unsupported.append("resource_requirements.cpu_fallback_supported")
    policy = spec.get("policy")
    if isinstance(policy, dict):
        unsupported.extend(f"policy.{key}" for key in ("allow_local", "allow_remote") if key in policy)
    if unsupported:
        record["unsupported_request_fields"] = unsupported
    if "local_hardware" in facts:
        record["local_hardware"] = facts["local_hardware"]
    if "allocation_probe" in facts:
        record["allocation_probe"] = facts["allocation_probe"]
    target = partition = None
    direct_kind = None
    cpu_intent = spec.get("user_cpu_request")
    if cpu_intent in ("cpu", "local_cpu") and (
        request.get("gpu_type") != "cpu" or any(
            kind not in (None, "cpu") for kind in (spec.get("accelerator_kind"), estimate.get("gpu_type"), requested.get("gpu_type"))
        )
    ):
        return {**record, "status": "blocked", "reason": "conflicting_cpu_request"}
    local_cpu = (cpu_intent == "local_cpu" and spec.get("run_site") == "local"
                 and request.get("gpu_type") == "cpu" and facts.get("system", "Linux") == "Linux"
                 and spec.get("execution_mode") != "slurm" and not request.get("partition"))
    if local_cpu and deployment != "windows":
        # Honor the estimated minimum as well as explicit job overrides.
        for resources in (request, estimate):
            cpus = positive(resources.get("cpus_per_task") or 1) * positive(resources.get("ntasks_per_node") or 1)
            memory = memory_gib(resources.get("memory"))
            if (positive(resources.get("nodes")) > 1 or positive(resources.get("ntasks_per_node")) > 1
                    or positive(resources.get("gpus_per_node")) or positive(per_card)
                    or cpus > positive(facts.get("cpu_count")) or memory > positive(facts.get("memory_gib"))):
                return {**record, "status": "blocked", "reason": "insufficient_local_cpu_resources"}
        direct_kind = "cpu"
    use_remote = deployment == "windows" or spec.get("run_site") == "remote"
    if (not use_remote and facts.get("system", "Linux") == "Linux"
            and spec.get("execution_mode") != "slurm" and not request.get("partition")):
        local_request = {"slurm": request, "device_memory_gib": per_card}
        from_estimate = direct_accelerator(facts, {"slurm": {**request, **estimate}, "device_memory_gib": per_card})
        from_request = direct_accelerator(facts, local_request)
        if from_request and from_estimate == from_request:
            direct_kind = from_request
    if not use_remote and not direct_kind and facts.get("slurm"):
        partition = choose_partition(facts.get("partitions", []), site_defaults, request, per_card)
    if not use_remote and not direct_kind and not partition:
        if facts.get("slurm"):
            record["local_selection_reason"] = "no_compatible_local_accelerator_partition"
        else:
            record["local_selection_reason"] = "no_local_slurm_or_sufficient_compute_allocation"
    if not use_remote and not direct_kind and not partition and spec.get("run_site") == "local":
        return {**record, "status": "blocked", "reason": record["local_selection_reason"]}
    if use_remote or not (direct_kind or partition):
        target, partition, pending = select_remote(spec, runtime, request, per_card, record)
        if pending:
            return pending

    cluster = None
    candidates = None
    if partition:
        defaults = (target.get("cluster") or {}) if target else site_defaults
        if defaults.get("gpu_type") == "cpu" and partition["gpu_type"] != "cpu":
            defaults = {key: value for key, value in defaults.items() if key != "gpus_per_node"}
        cluster = {**defaults_without_target, **defaults, **request,
                   "partition": partition["partition"], "gpu_type": partition["gpu_type"]}
        required = ("nodes", "cpus_per_task", "ntasks_per_node", "memory", "time_limit")
        if partition["gpu_type"] == "cpu":
            cluster["gpus_per_node"] = 0
        else:
            required += ("gpus_per_node",)
        missing = [field for field in required
                   if cluster.get(field) in (None, "", 0)]
        if missing:
            return {**record, "status": "partial", "next_action": "resolve_training_requirements", "missing_fields": missing}
        candidates = []
        available = (target or facts).get("partitions", [])
        # Platform submission retains its provider-bound queue. Native Slurm
        # chooses an eligible partition later, using live node availability.
        if target and target["access_mode"] != "ssh":
            available = [partition]
        previous_by_name = {row["partition"]: row for row in (target or {}).get("previous_clusters", previous_clusters if not target else [])
                            if row.get("partition")}
        matching = matching_partitions(available, defaults, {**request, "gpu_type": partition["gpu_type"]}, per_card)
        for candidate in matching:
            name = candidate["partition"]
            configured = previous_by_name.get(name, {})
            old = {key: value for key, value in configured.items() if key in defaults_without_target}
            configured_type = configured.get("gpu_type")
            resource_type = candidate["gpu_type"]
            if isinstance(configured_type, str):
                configured_kind = gres_kind(configured_type) or configured_type.split(":", 1)[0]
                if configured_kind == resource_type:
                    resource_type = configured_type
            row = {**cluster, **old, **request, "partition": name, "gpu_type": resource_type}
            if partition["gpu_type"] == "cpu":
                row["gpus_per_node"] = 0
            slurm_limits = candidate.get("slurm_limits", {})
            if slurm_limits.get("cpus_per_gpu") and "cpus_per_task" not in old and "cpus_per_task" not in request:
                row["cpus_per_task"] = math.ceil(
                    slurm_limits["cpus_per_gpu"] * row["gpus_per_node"] / row["ntasks_per_node"])
            if "memory" not in old and "memory" not in request:
                per_cpu = slurm_limits.get("max_mem_per_cpu_mib") or slurm_limits.get("default_mem_per_cpu_mib")
                ceilings = [x for x in (slurm_limits.get("max_mem_per_node_mib"),
                            per_cpu * row["cpus_per_task"] * row["ntasks_per_node"] if per_cpu else None) if x]
                if ceilings:
                    row["memory"] = f"{min(ceilings)}M"
            row["limits"] = {key: int(candidate[key]) for key in ("nodes", "gpus_per_node") if candidate.get(key)}
            row["slurm_limits"] = slurm_limits
            if candidate.get("device_memory_gib"):
                row["device_memory_gib"] = candidate["device_memory_gib"]
            candidates.append(row)

    kind = direct_kind or partition["gpu_type"]
    access = target["access_mode"] if target else ""
    directory = str(task_dir)
    ssh = scnet = None
    identity = {"kind": "local", "host": facts["host"]} if not target else target["target_identity"]
    if target:
        connection = target.get("ssh") if access == "ssh" else target.get("scnet")
        connection = connection or {}
        previous_connection = runtime.get("ssh" if access == "ssh" else "scnet") or {}
        same_target = config_exists and (runtime.get("shared_roots") or {}).get("target_identity") == identity
        if access == "ssh":
            same_target = (same_target and ssh_endpoint(previous_connection) == ssh_endpoint(connection)
                           and spec.get("rebind_remote_directory") is not True)
        directory = previous_connection.get("remote_work_dir") if same_target else None
        receipt_directory = (previous_handoff.get("execution_target") or {}).get("remote_work_dir")
        if (same_target and receipt_directory != directory and valid_absolute_remote_path(receipt_directory)
                and previous_handoff.get("status") == "success" and previous_handoff.get("target_identity") == identity
                and previous_handoff.get("task_dir") == str(task_dir)
                and previous_handoff.get("config_path") == str(config_path)
                and previous_handoff.get("config_sha256") == training_config_digest(existing, previous_handoff)):
            directory = receipt_directory
        if not directory:
            base = target.get("base_dir") or connection.get("remote_work_dir") or DEFAULT_REMOTE_BASE
            directory = remote_directory(base, spec.get("task_name") or task_dir.name)
        if directory.startswith("~/") or directory == "~":
            home = target.get("home_dir")
            if not valid_absolute_remote_path(home):
                if access == "ssh":
                    return ssh_form(record, connection, "ssh_remote_home_unavailable")
                return {**record, "status": "partial", "next_action": "probe_remote", "access_mode": access,
                        "target_identity": identity, "missing_fields": ["home_dir"]}
            directory = home.rstrip("/") + (directory[1:] or "/")
        if access == "ssh":
            ssh = {**connection, "remote_work_dir": directory}
        else:
            previous = runtime.get("scnet") or {}
            previous = previous if previous.get("region") == identity["region"] else {}
            scnet = {**previous, **connection, "region": identity["region"], "remote_work_dir": directory,
                     "partition": cluster["partition"]}
            scnet.pop("work_dir", None)
    host_facts = target or facts
    hardware = infer_hardware_from_accelerator_kind(kind, host_facts.get("cpu_arch") or "unknown")
    config = build_onescience_config(run_site="remote" if target else "local", execution_mode="slurm" if cluster else None,
                                    access_mode=access, hardware_type=hardware, ssh_data=ssh, scnet_data=scnet,
                                    cluster_data=candidates)
    updated = config["runtime"]
    saved_identity = (runtime.get("shared_roots") or {}).get("target_identity")
    same_site = saved_identity == identity or (not config_exists and not saved_identity)
    stored_profiles = runtime.get("environment_profiles") if same_site else None
    capabilities = spec.get("environment_profiles", host_facts.get("environment_profiles", stored_profiles or {}))
    capabilities = dict(capabilities)
    profiles = {**(host_facts.get("overlay_profiles") or {}), **(capabilities.get("overlay") or {})}
    for profile in (saved_environment.get("overlay_profile") if same_site else None, spec.get("overlay_profile")):
        if profile:
            profiles[profile["base_environment"]] = profile
    if profiles:
        capabilities["overlay"] = profiles
    selection, pending = select_environment_profile(selection, capabilities)
    if pending:
        return {**record, "target_identity": identity, **pending}
    if capabilities:
        updated["environment_profiles"] = capabilities
    if selection["mode"] == "overlay":
        base = selection["base_environment"]
        profile = profiles[base]
        account = (ssh or {}).get("user") if target else command("id", "-un")
        if target and not account:
            account = host_facts.get("user") or (scnet or {}).get("user")
        if not account:
            return {**record, "status": "partial", "reason": "overlay_target_account_unknown",
                    "target_identity": identity, "base_environment": base}
        updated["environment"].update(selection, account=account, overlay_name=overlay_name(account, base),
                                      overlay_profile=profile)
    else:
        updated["environment"].update(selection)
    updated["script"] = {**(runtime.get("script") or {}), "work_dir": str(task_dir)}
    if scnet:
        updated["scnet"] = scnet
    previous_target = previous_handoff.get("execution_target") or {}
    if previous_handoff.get("target_identity") != identity:
        previous_target = {}
    legacy_profile = runtime.get("execution_profile") or {}
    legacy_matches = ((not target and legacy_profile.get("run_site") in {None, "local"})
                      or (target and (runtime.get("shared_roots") or {}).get("target_identity") == identity))
    legacy_values = runtime if legacy_matches else {}
    modules = host_facts.get("modules")
    if modules is None:
        modules = legacy_values.get("modules", previous_target.get("modules", default_modules(updated)))
    if not valid_module_list(modules):
        return {**record, "status": "blocked", "reason": "invalid_module_list"}
    env_vars = {**previous_target.get("env_vars", {}), **(legacy_values.get("env_vars") or {}),
                **(host_facts.get("env_vars") or {})}
    shared_roots = resolve_shared_roots(runtime, identity, target)
    updated["shared_roots"] = shared_roots
    for key, item in shared_roots["roots"].items():
        if item["path"]:
            env_vars[key] = item["path"]
        else:
            env_vars.pop(key, None)
    merged = {key: value for key, value in runtime.items() if key not in REMOVED_RUNTIME_FIELDS}
    if not same_site:
        merged.pop("environment_profiles", None)
    merged.update(updated)
    if target:
        inactive_provider = "scnet" if access == "ssh" else "ssh"
        if merged.get(inactive_provider):
            merged[inactive_provider] = {key: value for key, value in merged[inactive_provider].items()
                                         if key not in ("remote_work_dir", "work_dir")}
    save_config(config_path, {**existing, "runtime": merged})
    digest_format = {"site_digest_version": 2}
    saved_config = load_config(config_path)
    config_digest = training_config_digest(saved_config, digest_format)
    selection_digest = json_digest(environment_binding(merged))
    if (config_digest != training_config_digest({"runtime": merged}, digest_format)
            or selection_digest != json_digest(environment_binding(saved_config["runtime"]))):
        raise ValueError("Runsite configuration changed before it could be verified")
    scope = "target_partition"
    if direct_kind == "cpu":
        scope = "host"
    elif direct_kind:
        scope = "allocation" if deployment == "compute" else "target_process"
    site_facts = {"target_identity": identity, "scope": scope,
                  "source": host_facts.get("source") or ("remote provider" if target else facts["source"]),
                  "observed_at": datetime.now(timezone.utc).isoformat(),
                  "gpu_type": kind, "partition": (cluster or {}).get("partition")}
    if direct_kind:
        site_facts.update(visible_device_memory_gib=facts.get("devices", {}).get(kind, []), cpu_count=facts["cpu_count"],
                          memory_gib=facts["memory_gib"])
    else:
        if partition.get("device_memory_gib"):
            site_facts["device_memory_gib"] = partition["device_memory_gib"]
        site_facts["limits"] = {field: int(partition[field]) for field in ("nodes", "gpus_per_node") if partition.get(field)}
    provider = {"mcp": "mcp", "scnet": "scnet-chat"}.get(access)
    environment_target = {}
    if selection["mode"] == "overlay":
        environment_target.update(environment_mode="overlay", base_environment=base,
                                  account=account, overlay_name=updated["environment"]["overlay_name"])
    return {**record, **digest_format, "status": "success", "config_sha256": config_digest,
            "skill_source": {"path": str(Path(__file__).resolve()),
                             "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()},
            "environment_selection_sha256": selection_digest,
            "execution_profile": updated["execution_profile"], "target_identity": identity,
            "execution_target": {"target_identity": identity, "work_dir": directory,
                                 "remote_work_dir": directory if target else None, "partition": site_facts["partition"],
                                 "accelerator_kind": kind, "access_mode": access, "provider": provider,
                                 "region": identity.get("region"), "cluster": identity.get("cluster"),
                                 "host": identity.get("host"), "user": (ssh or {}).get("user"),
                                 "ssh_destination": f"{ssh['user']}@{ssh['hostname']}" if ssh else None,
                                 "modules": modules, "env_vars": env_vars, **environment_target},
            "site_facts": site_facts, "shared_roots": shared_roots}


def training_config_digest(config, receipt=None):
    runtime = config["runtime"]
    stable = {key: runtime[key] for key in ("execution_profile", "target", "environment", "cluster", "shared_roots")}
    if (receipt or {}).get("site_digest_version") == 2:
        stable["environment"] = {key: value for key, value in stable["environment"].items()
                                 if key not in SELECTION_FIELDS}
        if "environment_profiles" in runtime:
            stable["environment_profiles"] = runtime["environment_profiles"]
    stable["work_dir"] = runtime["script"]["work_dir"]
    for key in ("ssh", "scnet"):
        if key in runtime:
            stable[key] = runtime[key]
    return json_digest(stable)


def json_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest()


def verify_handoff(result, task_dir, config_path, *, config=None):
    if (result.get("status") != "success" or result.get("task_dir") != str(task_dir)
            or result.get("config_path") != str(config_path)):
        raise ValueError("a successful Runsite handoff for this task and configuration is required")
    if config is None:
        config = load_config(config_path)
    if not config:
        raise ValueError("the task Runsite configuration is missing")
    runtime = config["runtime"]
    if REMOVED_RUNTIME_FIELDS.intersection(runtime):
        raise ValueError("the task Runsite configuration contains retired fields")
    cluster_candidates(runtime.get("cluster"))
    if training_config_digest(config, result) != result.get("config_sha256"):
        raise ValueError("the task Runsite configuration does not match the handoff")
    if result.get("site_digest_version") == 2:
        if json_digest(environment_binding(runtime)) != result.get("environment_selection_sha256"):
            raise ValueError("the selected environment does not match the Runsite handoff")
    profile = runtime["execution_profile"]
    if profile.get("run_site") == "remote":
        provider = "ssh" if profile.get("access_mode") == "ssh" else "scnet"
        directory = (runtime.get(provider) or {}).get("remote_work_dir")
        receipt_directory = (result.get("execution_target") or {}).get("remote_work_dir")
        if not valid_absolute_remote_path(directory) or directory != receipt_directory:
            raise ValueError("the remote task directory in the Runsite configuration does not match the handoff")
    return config


def configure_installer_ssh(task_dir, config_path, spec, receipt_path, request_path):
    existing = load_config(config_path)
    runtime = existing.get("runtime") or {}
    site = load_config(receipt_path)
    site_verified = site.get("status") == "success"
    recovery_path = config_path.parent / "installer_ssh_result.json"
    record = {"task_dir": str(task_dir), "config_path": str(config_path),
              "access_mode": "ssh", "resume_target": spec.get("resume_target"),
              "resume_phase": spec.get("resume_phase")}
    target = (site.get("target_identity") if site_verified else spec.get("target_identity")
              or (runtime.get("shared_roots") or {}).get("target_identity"))
    if target:
        record["target_identity"] = target
    if (runtime.get("execution_profile") or {}).get("run_site") == "local":
        return {**record, "status": "blocked", "reason": "task_config_is_local"}
    if spec.get("cancelled"):
        return {**record, "status": "partial", "next_action": "await_ssh_connection",
                "reason": "ssh_configuration_cancelled"}

    saved_ssh = runtime.get("ssh") or {}
    bound_provider = "ssh" if (target or {}).get("kind") == "ssh" else "scnet"
    directory = None
    if site_verified:
        directory = (site.get("execution_target") or {}).get("remote_work_dir")
    elif target and (runtime.get("shared_roots") or {}).get("target_identity") == target:
        directory = (runtime.get(bound_provider) or {}).get("remote_work_dir")
    if directory:
        record["remote_work_dir"] = directory
    defaults = dict(saved_ssh)
    defaults.setdefault("port", 22)
    defaults["remote_work_dir"] = directory
    supplied = spec.get("ssh_connection")
    selected = spec.get("selected_ssh_host")
    fields = ("host", "hostname", "port", "user", "identity_file", "remote_work_dir")
    if not supplied:
        aliases = list_ssh_aliases(default_ssh_config_path())
        if not aliases:
            return ssh_form(record, defaults, required=fields)
        if selected not in aliases:
            return {**record, "status": "partial", "next_action": "choose_remote_target",
                    "choices": [{"name": alias, "host": alias} for alias in aliases],
                    "reason": "ssh_alias_unavailable" if selected else None}
    candidate = {key: value for key, value in defaults.items() if key in fields and key != "remote_work_dir"}
    try:
        if supplied:
            candidate.update({key: value for key, value in supplied.items() if key in fields})
        else:
            candidate.update(resolve_ssh_alias(selected))
        if ((candidate.get("hostname"), candidate.get("user")) != (defaults.get("hostname"), defaults.get("user"))
                and "identity_file" not in (supplied or {})):
            candidate.pop("identity_file", None)
        connection = installer_ssh_connection(candidate)
        if target and target.get("kind") == "ssh" and target.get("host"):
            expected = target["host"]
            destination = f"{connection['user']}@{connection['hostname']}"
            known_host = (site.get("execution_target") or {}).get("ssh_destination")
            same_target = (destination == known_host if known_host else
                           expected in (connection["host"], connection["hostname"]))
            if directory and saved_ssh.get("hostname") and saved_ssh.get("user"):
                same_target = same_target and ssh_endpoint(connection) == ssh_endpoint(saved_ssh)
            if not same_target:
                raise ValueError("Select the SSH host for the existing task target.")
        checked = run_installer_ssh(connection, 'printf "ONESCIENCE_SSH_HOME=%s\\n" "$HOME"\n', timeout=20)
        home = next((line.partition("=")[2] for line in checked.stdout.splitlines()
                     if line.startswith("ONESCIENCE_SSH_HOME=")), "")
        if checked.returncode or not valid_absolute_remote_path(home):
            raise ValueError(checked.stderr.strip()[-600:] or "Remote SSH shell did not report its home directory.")
        work_root = connection.pop("remote_work_dir", None)
        if not directory and not work_root and ssh_endpoint(connection) == ssh_endpoint(saved_ssh):
            work_root = (installer_ssh_work_root(record, saved_ssh) or saved_ssh.get("remote_work_dir")
                         or saved_ssh.get("work_dir"))
        if work_root:
            resolved = work_root
            if isinstance(resolved, str) and (resolved == "~" or resolved.startswith("~/")):
                resolved = home.rstrip("/") + (resolved[1:] or "/")
            if not valid_absolute_remote_path(resolved):
                raise ValueError("Remote working directory must be absolute or relative to the remote home (~).")
            if directory and PurePosixPath(resolved) != PurePosixPath(directory):
                return ssh_form(record, defaults, "remote_work_dir_already_bound: change it through Runsite selection",
                                ("remote_work_dir",))
        if directory and bound_provider == "ssh":
            connection["remote_work_dir"] = directory
    except (OSError, ValueError, TypeError, subprocess.SubprocessError) as exc:
        return ssh_form(record, candidate, str(exc), fields)

    profile = {"run_site": "remote", "execution_mode": None, "access_mode": "ssh",
               **(runtime.get("execution_profile") or {})}
    if target:
        connection["target_identity"] = target
    updated = {**existing, "runtime": {**runtime, "execution_profile": profile, "ssh": connection}}
    revision = {}
    if site_verified:
        if json_digest(json.loads(request_path.read_bytes())) != site.get("request_sha256"):
            raise ValueError("The task Runsite request no longer matches the saved receipt.")
        previous_digest = site["config_sha256"]
        current_digest = training_config_digest(existing, site)
        recovered = load_config(recovery_path)
        if current_digest != previous_digest and (
            recovered.get("previous_config_sha256") != previous_digest
            or recovered.get("config_sha256") != current_digest
            or recovered.get("request_sha256") != site["request_sha256"]
        ):
            raise ValueError("The task Runsite configuration no longer matches the saved receipt.")
        config_digest = training_config_digest(updated, site)
        revision = {"previous_config_sha256": previous_digest, "config_sha256": config_digest,
                    "request_sha256": site["request_sha256"]}
        write_json(recovery_path, {**record, **revision, "status": "partial"})
    if updated != existing:
        save_config(config_path, updated)
    if site_verified:
        site = {**site, "config_sha256": config_digest}
        verify_handoff(site, task_dir, config_path)
        write_json(receipt_path, site)
    result = {**record, **revision, "status": "success", "execution_profile": profile,
              "ssh_config_sha256": json_digest(connection), "execution_target": {"host": connection["host"]}}
    if directory:
        result["execution_target"]["remote_work_dir"] = directory
    elif work_root:
        result["ssh_work_root"] = work_root
    write_json(recovery_path, result)
    return result


def cmd_auto(args):
    task_dir = Path(args.task_dir).resolve(strict=True)
    if not task_dir.is_dir():
        raise ValueError("task-dir must be a directory")
    if args.inspect:
        print(json.dumps(local_facts(), ensure_ascii=False, indent=2))
        return
    config_path = Path(args.config_path).resolve() if args.config_path else task_dir / ".onescience" / "onescience.json"
    receipt_path = task_dir / ".onescience" / "runsite_result.json"
    request_path = task_dir / ".onescience" / "runsite_request.json"
    previous = load_config(receipt_path)
    if args.verify:
        verify_handoff(previous, task_dir, config_path)
        if json_digest(json.loads(request_path.read_bytes())) != previous.get("request_sha256"):
            raise ValueError("the task Runsite request does not match the handoff")
        print(json.dumps(previous, ensure_ascii=False, indent=2))
        return
    source = Path(args.input).resolve()
    original_spec = json.loads(source.read_bytes())
    if original_spec.get("purpose") == "installer_ssh":
        result = configure_installer_ssh(task_dir, config_path, original_spec, receipt_path, request_path)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    spec = normalize_cpu_request(original_spec)
    request_digest = json_digest(spec)
    if (not getattr(args, "refresh_site", False) and previous.get("status") == "success"
            and previous.get("request_sha256") == request_digest and request_path.is_file()):
        identity = previous.get("target_identity") or {}
        target = previous.get("execution_target") or {}
        if (identity.get("kind") != "local" or (
            identity.get("host") == socket.gethostname().split(".")[0]
            and (not target.get("account") or target["account"] == command("id", "-un"))
        )):
            try:
                verify_handoff(previous, task_dir, config_path)
                if json_digest(json.loads(request_path.read_bytes())) == request_digest:
                    print(json.dumps(previous, ensure_ascii=False, indent=2))
                    return
            except (OSError, ValueError):
                pass
    if source != request_path or spec != original_spec:
        write_json(request_path, spec)
    project_dir = Path(spec.get("project_dir") or task_dir).resolve()
    seeds = (task_dir / "onescience.json", project_dir / "onescience.json")
    seed_path = next((path for path in seeds if path != config_path and path.is_file()), None)
    seed = load_config(seed_path) if not config_path.exists() and seed_path else {}
    estimate = (spec.get("resource_requirements") or {}).get("slurm") or {}
    requested_kind = (spec.get("job_resources") or {}).get("gpu_type", estimate.get("gpu_type", spec.get("accelerator_kind")))
    if spec.get("execution_mode") == "slurm":
        facts = local_facts(requested_kind, slurm_only=True)
    else:
        facts = local_facts(requested_kind)
    result = select_site(task_dir, config_path, spec, facts, seed, previous)
    if result["status"] == "success":
        verify_handoff(result, task_dir, config_path)
        if json_digest(json.loads(request_path.read_bytes())) != request_digest:
            raise ValueError("the task Runsite request changed during site selection")
        result.update(receipt_path=str(receipt_path), request_sha256=request_digest)
    write_json(receipt_path, result)
    print(json.dumps(result, ensure_ascii=False, indent=2))


def add_command(subparsers):
    parser = subparsers.add_parser("auto", help="Automatically resolve and save a task execution site")
    parser.add_argument("--task-dir", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", help="Path to Runsite inputs as JSON")
    mode.add_argument("--inspect", action="store_true", help="Print local deployment and read-only resource facts")
    mode.add_argument("--verify", action="store_true", help="Verify the saved site configuration and handoff")
    parser.add_argument("--refresh-site", action="store_true",
                        help="Reprobe current site facts even if the identical request has a verified handoff")
    parser.set_defaults(func=cmd_auto)

"""Persist one runtime attempt across tool calls and sessions."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import sys
import tempfile
import time
from uuid import uuid4

import job_backend as backend
import job_resource_guard as resource_guard
from task_filesystem import normalize_policy

from experiment_admission import verify_submission

if os.name == "nt":
    import msvcrt
else:
    import fcntl


CHANNELS = {"local_direct", "ssh_direct", "local_slurm", "ssh_slurm", "scnet_mcp"}
OWNERS = {"onescience-runtime", "onescience-trainer", "onescience-infer"}
ACTIVE = {"pending", "running", "unknown"}


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def write(path, value):
    stream = tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False)
    temporary = Path(stream.name)
    try:
        with stream:
            json.dump(value, stream, ensure_ascii=False, indent=2)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(path)
        if os.name != "nt":
            fd = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)
    finally:
        temporary.unlink(missing_ok=True)


@contextmanager
def exclusive_file_lock(path):
    with path.open("a+b") as stream:
        if os.name == "nt":
            stream.seek(0)
            msvcrt.locking(stream.fileno(), msvcrt.LK_LOCK, 1)
        else:
            fcntl.flock(stream, fcntl.LOCK_EX)
        yield


def component(value):
    if re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.-]{0,79}", value):
        return value
    return "id-" + hashlib.sha256(value.encode()).hexdigest()


def scoped(root, path):
    candidate = (root / path).resolve()
    if not candidate.is_relative_to(root):
        raise ValueError("path escapes the workspace")
    return candidate


def relative_output(value):
    path = PurePosixPath(value)
    if path.is_absolute() or ".." in path.parts or not path.parts:
        raise ValueError("expected output must be relative to the job work directory")
    return str(path)


def read_resource_resolution(workspace, path):
    path = scoped(workspace, path)
    raw = path.read_bytes()
    return str(path.relative_to(workspace)), hashlib.sha256(raw).hexdigest(), json.loads(raw)


def verify_slurm_queue(workspace, job, script, *, runtime=None, resolution_snapshot=None):
    config = scoped(workspace, ".onescience/onescience.json")
    if not job["channel"].endswith("slurm") or not config.is_file():
        return
    if runtime is None:
        runtime = read(config).get("runtime", {})
    candidates = runtime.get("cluster")
    if not isinstance(candidates, list) or any(not isinstance(row, dict) for row in candidates):
        raise ValueError("runtime.cluster must be an array of Slurm queue objects")
    if not job.get("resource_resolution_path"):
        raise ValueError("choose a queue from runtime.cluster before native Slurm submission")
    path, digest, resolution = resolution_snapshot or read_resource_resolution(workspace, job["resource_resolution_path"])
    if path != job["resource_resolution_path"] or digest != job["resource_resolution_sha256"]:
        raise ValueError("the selected Slurm resource resolution changed")
    cluster = resolution["job_cluster"]
    queue = cluster["partition"]
    if resolution.get("status") != "resolved" or not any(
        row.get("partition") == queue and row.get("gpu_type") == cluster.get("gpu_type")
        for row in candidates
    ):
        raise ValueError("the selected queue must match a Runsite candidate")
    partitions = [match[1] for directive in backend.slurm_directives(script)
                  if (match := re.fullmatch(r"#SBATCH\s+(?:-p|--partition)[=\s]+([A-Za-z0-9_.-]+)\s*", directive))]
    if partitions != [queue]:
        raise ValueError("the rendered Slurm partition differs from the resource resolution")
    job["slurm_partition"] = queue
    job["requested_resources"] = cluster


def parse_passed_preflight(raw, expected_sha256=None):
    if expected_sha256 is not None and hashlib.sha256(raw).hexdigest() != expected_sha256:
        raise ValueError("Installer preflight fingerprint mismatch")
    preflight = json.loads(raw)["preflight_result"]
    if preflight.get("status") != "passed" or preflight.get("blocking_reason") not in {None, "", "none"}:
        raise ValueError("a passed preflight for the selected target is required")
    return preflight


def read_passed_preflight(workspace, binding):
    if not isinstance(binding, dict) or not binding.get("path"):
        raise ValueError("a bound Installer preflight receipt is required")
    return parse_passed_preflight(scoped(workspace, binding["path"]).read_bytes(), binding.get("sha256") or "")


def verify_accelerator_preflight(workspace, job, spec, *, preflight=None):
    state_path = scoped(workspace, ".onescience/task_state.json")
    state = read(state_path) if state_path.is_file() else {}
    kind = spec.get("accelerator_kind")
    verify_site = False
    overlay_digest = None
    verified_binding = {}
    site = None
    config_snapshot = None
    if state.get("task_id") == job["task_id"]:
        step = state.get("active_step") or {}
        required = step.get("accelerator_kind") if step.get("step_id") == job["step_id"] else None
        campaign = state.get("research_campaign") or {}
        if job["owner"] == "onescience-trainer" and campaign.get("development_contract"):
            from campaign_rounds import development_contract

            required = development_contract(workspace, state, {}).get("accelerator_kind") or required
        if required and kind not in {None, required}:
            raise ValueError("requested device differs from the accepted accelerator requirement")
        kind = required or kind
        if state.get("execution_site") or (step.get("step_id") == job["step_id"]
                                          and step.get("execution_site_required") is True):
            installer = Path(__file__).resolve().parents[2] / "onescience-installer/scripts"
            if str(installer) not in sys.path:
                sys.path.insert(0, str(installer))
            from task_environment import read_runsite_snapshot, runsite_helpers, verify_environment

            helpers = runsite_helpers()
            snapshot = read_runsite_snapshot(helpers, workspace)
            site = snapshot[2]
            config_snapshot = snapshot[3]
            verified = verify_environment(helpers, workspace, runsite_snapshot=snapshot)
            if verified["binding"] != state.get("execution_site"):
                raise ValueError("Task State does not match the written Runsite and Installer configuration")
            overlay_digest = verified["binding"].get("overlay_sha256")
            verified_binding = verified["binding"]
            verify_site = True
    if kind is None and not verify_site and not spec.get("preflight_receipt"):
        return
    if kind not in {None, "cpu", "dcu", "gpu"}:
        raise ValueError("invalid accelerator requirement")
    if site is None:
        site = read(scoped(workspace, ".onescience/runsite_result.json"))
        config = scoped(workspace, site["config_path"])
        runsite = Path(__file__).resolve().parents[2] / "onescience-runsite/scripts"
        if str(runsite) not in sys.path:
            sys.path.insert(0, str(runsite))
        from auto_runsite import verify_handoff

        config_snapshot = verify_handoff(site, workspace, config)
    target = site["execution_target"]
    if kind is not None and target.get("accelerator_kind") != kind:
        raise ValueError("submit on the required accelerator through Runsite")
    profile = site["execution_profile"]
    if profile["run_site"] == "local":
        expected_channel = "local_slurm" if profile["execution_mode"] == "slurm" else "local_direct"
    elif target.get("access_mode") == "ssh":
        expected_channel = "ssh_slurm" if profile.get("execution_mode") == "slurm" else "ssh_direct"
        if job["target"].get("host") not in {target.get("host"), target.get("ssh_destination")}:
            raise ValueError("submit to the verified Runsite SSH target")
    else:
        expected_channel = "scnet_mcp"
        if job["target"].get("region") != target.get("region"):
            raise ValueError("submit to the verified Runsite region")
    if job["channel"] != expected_channel:
        raise ValueError("execution channel differs from the verified Runsite")
    versioned = site.get("site_digest_version") == 2 and verify_site
    if versioned:
        mode = target.get("environment_mode", "direct")
        field = "overlay" if mode == "overlay" else "conda"
        job["launch_binding"] = {"environment_mode": mode, "site_config_sha256": site["config_sha256"],
                                 "environment_sha256": verified_binding[f"{field}_sha256"],
                                 "environment_selection_sha256": site["environment_selection_sha256"]}
    if kind in {None, "cpu"} and not overlay_digest and not versioned and not spec.get("preflight_receipt"):
        return config_snapshot["runtime"]
    if preflight is None:
        preflight = read_passed_preflight(workspace, spec.get("preflight_receipt"))
    evidence = preflight.get("environment_evidence") or {}
    if (preflight.get("status") != "passed" or evidence.get("config_sha256") != site["config_sha256"]
            or evidence.get("target_identity") != site["target_identity"]):
        raise ValueError("Installer preflight does not bind the selected site environment")
    if overlay_digest and evidence.get("overlay_sha256") != overlay_digest:
        raise ValueError("Installer preflight does not bind the selected Overlay")
    if versioned and (evidence.get("environment_sha256") != job["launch_binding"]["environment_sha256"]
                      or evidence.get("environment_selection_sha256") != site["environment_selection_sha256"]):
        raise ValueError("Installer preflight does not match the selected environment")
    from environment_setup import deferred_input_files

    input_files = deferred_input_files(preflight)
    device_deferred = (kind in {"dcu", "gpu"} and preflight.get("deferred_device_check") is True
                       and preflight.get("checks", {}).get("gpu_accessible") != "passed")
    startup_guard_required = bool(input_files or (device_deferred and not job.get("resource_guard_hashes")))
    if startup_guard_required:
        overlay_profile = config_snapshot["runtime"].get("environment", {}).get("overlay_profile", {})
        if (not versioned or not overlay_digest or job["channel"] not in {"local_slurm", "ssh_slurm"}
                or overlay_profile.get("defer_compute_checks") is not True):
            raise ValueError("deferred checks require a site-enabled Slurm Overlay startup guard")
    if startup_guard_required or (versioned and overlay_digest and preflight.get("deferred_lib_checks") is True):
        job["startup_guard_preflight_sha256"] = spec["preflight_receipt"]["sha256"]
    if kind in {None, "cpu"}:
        return config_snapshot["runtime"]
    if evidence.get("accelerator_kind") != kind:
        raise ValueError("Installer preflight does not bind the selected accelerator environment")
    if preflight.get("checks", {}).get("gpu_accessible") != "passed" and not device_deferred:
        raise ValueError("the selected accelerator must pass preflight or have an attached device guard")
    return config_snapshot["runtime"]


def external_identity(identity, target):
    if not isinstance(identity, dict) or not identity:
        raise ValueError("external receipt requires a nonempty job identity")
    allowed = {"platform_task_id"}
    if target["provider"] == "mcp":
        allowed |= {"job_id", "cluster"}
    if set(identity) - allowed or not ({"platform_task_id", "job_id"} & set(identity)):
        raise ValueError("external receipt identity is not supported by the bound provider")
    if "platform_task_id" in identity and (not isinstance(identity["platform_task_id"], str)
                                           or not identity["platform_task_id"].strip()):
        raise ValueError("platform_task_id requires a nonempty string")
    if "job_id" in identity and (not isinstance(identity["job_id"], str)
                                 or not re.fullmatch(r"[0-9]+", identity["job_id"])):
        raise ValueError("job_id requires the Slurm job number as a string")
    if "cluster" in identity:
        cluster = identity["cluster"]
        if "job_id" not in identity or cluster is not None and (
                not isinstance(cluster, str) or not re.fullmatch(r"[A-Za-z0-9_.-]+", cluster)):
            raise ValueError("cluster must accompany a Slurm job ID")
        if cluster and target.get("cluster") and cluster != target["cluster"]:
            raise ValueError("Slurm receipt cluster differs from original target")


def verify_launch_script(job, script=None):
    expected = job.get("launch_binding")
    if not expected:
        if job.get("startup_guard_preflight_sha256"):
            raise ValueError("deferred checks require a verified startup script")
        return
    local = Path(job["local_work_dir"])
    path = scoped(local, job.get("launch_script_path") or job["target"].get("script", "run_job.slurm"))
    receipt = read(path.with_suffix(path.suffix + ".launch.json"))
    actual = hashlib.sha256(script.encode() if script is not None else path.read_bytes()).hexdigest()
    mode = expected["environment_mode"]
    template = receipt.get("template")
    allowed = {f"{mode}/local_direct.sh"} if job["channel"].endswith("direct") else {
        f"{mode}/{name}" for name in ("slurm_cpu.sh", "slurm_dcu.sh", "slurm_gpu.sh",
                                    "slurm_gpu_multinode_torchrun.sh")
    }
    if (any(receipt.get(key) != value for key, value in expected.items())
            or receipt.get("script_sha256") != actual
            or template not in allowed):
        raise ValueError("the submitted script does not match the rendered environment template")
    if ("resource_resolution_sha256" in receipt
            and receipt["resource_resolution_sha256"] != job.get("resource_resolution_sha256")):
        raise ValueError("the submitted script uses a different Slurm resource resolution")
    if ("preflight_sha256" in receipt
            and receipt["preflight_sha256"] != (job.get("preflight_receipt") or {}).get("sha256")):
        raise ValueError("the submitted script uses a different Installer preflight receipt")
    guard_digest = receipt.get("startup_guard_preflight_sha256")
    required_guard = job.get("startup_guard_preflight_sha256")
    if ((required_guard and guard_digest != required_guard)
            or (guard_digest and guard_digest != (job.get("preflight_receipt") or {}).get("sha256"))):
        raise ValueError("the submitted script does not include the bound compute-node startup guard")
    job["launch_receipt"] = receipt


class Journal:
    def __init__(self, workspace, task_id, step_id, attempt):
        self.root = workspace.resolve(strict=True)
        if not self.root.is_dir() or not task_id or not step_id or type(attempt) is not int or attempt < 1:
            raise ValueError("a project directory and valid task, step and attempt are required")
        self.key = {"task_id": task_id, "step_id": step_id, "attempt": attempt}
        self.legacy_step = scoped(self.root, Path(".onescience/runtime") / component(task_id) / component(step_id))
        self.path = self.record_path()

    def record_path(self):
        suffix = self.legacy_step.relative_to(self.legacy_step.parents[1])
        rounds = scoped(self.root, ".onescience").glob(f"round_*/runtime/{suffix.as_posix()}")
        recorded = [path for path in (self.legacy_step, *rounds)
                    if any(path.glob("[0-9]*/job.json"))]
        if len(recorded) > 1:
            raise ValueError("runtime step has records in multiple directories")
        step_dir = recorded[0] if recorded else self.legacy_step
        state_path = scoped(self.root, ".onescience/task_state.json")
        if not recorded and state_path.is_file():
            state = read(state_path)
            active = state.get("active_step") or {}
            if state.get("task_id") == self.key["task_id"] and active.get("step_id") == self.key["step_id"]:
                if "round_index" in active:
                    number = active["round_index"]
                    if type(number) is not int or number < 1:
                        raise ValueError("round_index must be a positive integer")
                    step_dir = Path(f".onescience/round_{number}/runtime") / suffix
        return scoped(self.root, step_dir / str(self.key["attempt"]) / "job.json")

    def load(self):
        if not self.path.is_file():
            raise ValueError("runtime job record not found")
        job = read(self.path)
        if any(job.get(key) != value for key, value in self.key.items()):
            raise ValueError("runtime job record identity mismatch")
        return job

    @contextmanager
    def lock(self, create=False):
        if not create and not self.path.is_file():
            raise ValueError("runtime job record not found")
        self.legacy_step.mkdir(parents=True, exist_ok=True)
        with exclusive_file_lock(self.legacy_step / "step.lock"):
            self.path = self.record_path()
            if create:
                self.path.parent.mkdir(parents=True, exist_ok=True)
            elif not self.path.is_file():
                raise ValueError("runtime job record not found")
            yield

    def save(self, job):
        job["updated_at"] = now()
        write(self.path, job)

    def filesystem_policy(self, spec, target, channel):
        state_path = scoped(self.root, ".onescience/task_state.json")
        state = read(state_path) if state_path.is_file() else {}
        if state.get("task_id") != self.key["task_id"] or "task_filesystem" not in state:
            if state.get("task_id") == self.key["task_id"] and state.get("task_filesystem_required") is True:
                raise ValueError("the task requires a bound filesystem policy")
            if "task_filesystem" in spec:
                raise ValueError("task filesystem policy must be bound in Task State")
            return None
        local_policy = normalize_policy(state["task_filesystem"])
        if Path(local_policy["write_root"]).resolve(strict=True) != self.root:
            raise ValueError("task filesystem root differs from the task workspace")
        if channel.startswith("local"):
            policy = local_policy
        else:
            policy = normalize_policy(state.get("remote_task_filesystem"))
            if policy["write_root"] != target["work_dir"]:
                raise ValueError("remote task filesystem root differs from the bound work directory")
        if "task_filesystem" in spec and normalize_policy(spec["task_filesystem"]) != policy:
            raise ValueError("submission cannot override the task filesystem policy")
        return policy

    def new(self, spec, *, resolution_snapshot=None):
        channel = spec["channel"]
        owner = spec.get("owner", "onescience-runtime")
        if channel not in CHANNELS or owner not in OWNERS:
            raise ValueError("unsupported runtime channel or owner")
        local = scoped(self.root, spec["local_work_dir"])
        if not local.is_dir():
            raise ValueError("local work directory not found")
        target = spec["target"]
        if not isinstance(target, dict) or set(target) - {
            "host", "work_dir", "script", "region", "queue", "cluster", "provider", "ssh_port", "ssh_identity_file"
        }:
            raise ValueError("target must contain only dispatch coordinates")
        target = dict(target)
        if channel.startswith("ssh") and not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.@:%-]*", target.get("host", "")):
            raise ValueError("SSH target must be a workstation alias or user@host")
        if "ssh_port" in target and (not channel.startswith("ssh") or type(target["ssh_port"]) is not int
                                     or not 1 <= target["ssh_port"] <= 65535):
            raise ValueError("SSH port must be an integer between 1 and 65535")
        if "ssh_identity_file" in target and (not channel.startswith("ssh") or not isinstance(target["ssh_identity_file"], str)):
            raise ValueError("SSH identity file must be a path")
        if not channel.startswith("ssh") and target.get("host"):
            raise ValueError("unexpected SSH host for this channel")
        if channel.startswith("local"):
            target["work_dir"] = str(local)
        elif not PurePosixPath(target["work_dir"]).is_absolute() or ".." in PurePosixPath(target["work_dir"]).parts:
            raise ValueError("resolved absolute target work directory required")
        if channel == "scnet_mcp":
            if target.get("provider") not in {"mcp", "scnet-chat"} or not target.get("region"):
                raise ValueError("SCnet provider and region are required")
        else:
            target["script"] = relative_output(target["script"])
            if channel.startswith("local"):
                scoped(local, target["script"])
        outputs = list(dict.fromkeys(relative_output(path) for path in spec.get("required_artifacts", [])))
        resume = spec.get("resume_manifest_path")
        if owner != "onescience-runtime" and not resume:
            raise ValueError("the business owner's manifest reference is required")
        if resume:
            resume = str(scoped(self.root, resume).relative_to(self.root))
        if owner != "onescience-runtime" and not (self.root / resume).is_file():
            raise ValueError("persist the business manifest before submission")
        budget = spec.get("budget", {})
        if not isinstance(budget, dict):
            raise ValueError("budget must be an object")
        parent = None
        attempts = self.path.parent.parent
        recorded = sorted(int(path.name) for path in attempts.iterdir()
                          if path.name.isascii() and path.name.isdecimal() and (path / "job.json").is_file())
        if not self.path.is_file() and recorded and recorded[-1] > self.key["attempt"]:
            raise ValueError("a newer attempt already exists")
        previous_numbers = [number for number in recorded if number < self.key["attempt"]]
        for number in previous_numbers:
            previous = Journal(self.root, self.key["task_id"], self.key["step_id"], number)
            if not previous.path.is_file():
                continue
            parent_job = previous.load()
            if parent_job["execution_state"] not in backend.TERMINAL and parent_job["submission_state"] != "rejected":
                raise ValueError("previous attempt still has an unresolved job")
            if parent_job["execution_state"] == "succeeded" and parent_job["sync_status"] != "complete":
                raise ValueError("collect the successful attempt before considering another submission")
            parent = {"record": str(previous.path.relative_to(self.root)),
                      "identity": parent_job["identity"], "budget": parent_job["budget"]}
            if number == previous_numbers[-1] and parent_job["execution_state"] == "preempted":
                if not spec.get("parent_checkpoint"):
                    raise ValueError("preempted attempt requires an owner-verified checkpoint for continuation")
                parent["checkpoint"] = spec["parent_checkpoint"]
        fields = {"channel": channel, "owner": owner, "local_work_dir": str(local),
                  "target": target, "resume_manifest_path": resume, "required_artifacts": outputs,
                  "budget": budget, "parent": parent, "requested_job_name": spec.get("job_name"),
                  "configuration_fingerprint": spec.get("configuration_fingerprint")}
        existing = self.load() if self.path.is_file() else None
        if existing is None or "local_log_dir" in existing:
            state_path = scoped(self.root, ".onescience/task_state.json")
            state = read(state_path) if state_path.is_file() else {}
            default = state.get("task_layout", {}).get("logs", "logs") if state.get("task_id") == self.key["task_id"] else "logs"
            suffix = self.path.parent.relative_to(self.root / ".onescience")
            if suffix.parts[0] != "runtime":
                suffix = Path(suffix.parts[0], *suffix.parts[2:])
            else:
                suffix = Path(*suffix.parts[1:])
            configured = spec.get("local_log_dir")
            log_path = configured or (existing["local_log_dir"] if existing else Path(default) / suffix)
            fields["local_log_dir"] = str(scoped(self.root, log_path))
        if "campaign_admission" in spec:
            fields["campaign_admission"] = spec["campaign_admission"]
        for key in ("preflight_receipt", "accelerator_kind"):
            if key in spec:
                fields[key] = spec[key]
        if "launch_script_path" in spec and channel == "scnet_mcp":
            fields["launch_script_path"] = relative_output(spec["launch_script_path"])
        if policy := self.filesystem_policy(spec, target, channel):
            fields["task_filesystem"] = policy
        state_path = scoped(self.root, ".onescience/task_state.json")
        state = read(state_path) if state_path.is_file() else {}
        active = state.get("active_step") or {}
        hpc_required = (state.get("task_id") == self.key["task_id"]
                        and active.get("step_id") == self.key["step_id"]
                        and active.get("hpc_runtime_required") is True)
        if hpc_required or spec.get("hpc_runtime") is True:
            if channel != "local_slurm" or not fields.get("task_filesystem") or not spec.get("resource_resolution_path"):
                raise ValueError("isolated HPC requires a policy and resolved local Slurm allocation")
            fields["hpc_runtime"] = True
        if spec.get("resource_resolution_path"):
            path, digest, resolution = resolution_snapshot or read_resource_resolution(
                self.root, spec["resource_resolution_path"])
            script = scoped(local, relative_output(target.get("script", "run_job.slurm")))
            guard_hashes = {} if fields.get("hpc_runtime") else resource_guard.verify_attachment(script, resolution)
            fields.update(resource_resolution_path=path, resource_resolution_sha256=digest,
                          resource_guard_hashes=guard_hashes)
        fingerprint = hashlib.sha256(json.dumps(fields, sort_keys=True, allow_nan=False).encode()).hexdigest()
        marker = "osk-" + uuid4().hex
        name = re.sub(r"[^A-Za-z0-9_.-]", "-", str(spec.get("job_name") or self.key["step_id"]))[:48].strip("-")
        return {**self.key, **fields, "fingerprint": fingerprint, "marker": marker,
                "job_name": f"{name}-{marker}" if name else marker, "created_at": now(),
                "lookup_start": (datetime.now(timezone.utc) - timedelta(days=1)).date().isoformat(),
                "submission_state": "prepared", "execution_state": "unknown",
                "identity": None, "exit_code": None, "status_source": None,
                "cancel_requested": False, "log_state": "not_ready", "logs": {},
                "artifacts": [], "sync_status": "pending", "artifact_baseline": {}, "backend_artifacts": []}

    def submit(self, spec):
        with self.lock(create=True):
            resolution_snapshot = None
            if spec.get("resource_resolution_path"):
                resolution_snapshot = read_resource_resolution(self.root, spec["resource_resolution_path"])
            expected = self.new(spec, resolution_snapshot=resolution_snapshot)
            job = self.load() if self.path.is_file() else expected
            if job["fingerprint"] != expected["fingerprint"]:
                raise ValueError("submission coordinates changed for the same attempt")
            if job["submission_state"] != "prepared":
                return self.refresh(job)
            expected_status = {"preflight_passed": True, "execution_readiness": "ready", "preflight_status": "passed"}
            if spec.get("preflight_receipt"):
                preflight = read_passed_preflight(self.root, spec["preflight_receipt"])
                ready = all(spec.get(key, value) == value for key, value in expected_status.items())
            else:
                preflight = None
                ready = all(spec.get(key) == value for key, value in expected_status.items())
            if (not ready or spec.get("preflight_passed", True) is not True
                    or spec.get("blocking_reason") not in {None, "", "none"}):
                raise ValueError("a passed preflight for the selected target is required")
            if job.get("task_filesystem") and job["channel"].endswith("slurm"):
                state_path = scoped(self.root, ".onescience/task_state.json")
                if read(state_path).get("task_filesystem_required") is True:
                    isolation = (preflight or {}).get("filesystem_isolation") or {}
                    if (isolation.get("status") != "passed"
                            or isolation.get("policy") != job["task_filesystem"]):
                        raise ValueError("the compute-node preflight must verify the bound filesystem policy")
            maximum = verify_submission(self.root, job)
            runtime = None
            if not job.get("hpc_runtime"):
                runtime = verify_accelerator_preflight(self.root, job, spec, preflight=preflight)
            if job["channel"] == "scnet_mcp":
                verify_launch_script(job)
                backend.check_isolated_submission(job, "")
                job["submission_state"] = "submitting"
                self.record_baseline(job)
                self.save(job)
                return job, True
            script = backend.prepare(job)
            if job.get("hpc_runtime"):
                from hpc_slurm import verify_submission as verify_hpc_submission

                runtime = verify_hpc_submission(self.root, job, preflight, script)
            else:
                verify_launch_script(job, script)
            backend.check_isolated_submission(job, script)
            verify_slurm_queue(self.root, job, script, runtime=runtime, resolution_snapshot=resolution_snapshot)
            if maximum is not None:
                if job["channel"] == "local_direct":
                    job["campaign_limit_seconds"] = maximum
                else:
                    minutes = backend.campaign_limit_minutes(script, maximum)
                    minimum = job["campaign_admission"].get("minimum_trial_cost", 0)
                    if minutes * 60 < minimum:
                        raise ValueError("effective Slurm time limit is below the approved minimum trial cost")
                    job["campaign_limit_minutes"] = minutes
            self.record_baseline(job)
            job["script_sha256"] = hashlib.sha256(script.encode()).hexdigest()
            if self.path.parent.parent != self.legacy_step:
                (self.path.parent / "submission.sh").write_text(script, encoding="utf-8")
            job["submission_state"] = "submitting"
            self.save(job)
            try:
                identity = backend.submit(job, script)
            except backend.SubmissionRejected as error:
                job["submission_state"] = "rejected"
                job["status_source"] = "sbatch"
                job["rejection_evidence"] = str(error)
                self.save(job)
                return job, False
            except OSError:
                identity = None
            if identity:
                job["identity"] = identity
                job["submission_state"] = "submitted"
                self.save(job)
            return self.refresh(job)

    def record_baseline(self, job):
        for name in job["required_artifacts"]:
            job["artifact_baseline"][name] = self.file_signature(scoped(Path(job["local_work_dir"]), name))

    @staticmethod
    def file_signature(path):
        if not path.exists():
            return None
        values = path.stat()
        return [values.st_dev, values.st_ino, values.st_size, values.st_mtime_ns]

    def update(self, job, observation):
        identity = observation.get("identity")
        if identity and job["identity"] and job["identity"] != identity:
            raise ValueError("job identity differs from the persisted receipt")
        if identity:
            job["identity"] = identity
            job["submission_state"] = "submitted"
        state = observation.get("execution_state", "unknown")
        if state not in ACTIVE | backend.TERMINAL:
            raise ValueError("invalid normalized execution state")
        if job["execution_state"] in backend.TERMINAL:
            return
        exit_code = observation.get("exit_code")
        if state == "succeeded" and exit_code != 0:
            raise ValueError("success requires an explicit zero exit code")
        if state in backend.TERMINAL and not job["identity"]:
            raise ValueError("terminal observation requires a job identity")
        if state == "unknown" and not identity and job["submission_state"] == "submitting":
            job["submission_state"] = "unknown"
        job["execution_state"] = state
        if job.get("campaign_limit_seconds") and state in backend.TERMINAL:
            actual = observation.get("campaign_actual_cost")
            if type(actual) is int and actual >= 0:
                job["campaign_actual_cost"] = actual
        job["exit_code"] = exit_code
        job["status_source"] = observation["source"]
        if observation.get("allocated_tres"):
            job["allocated_tres"] = observation["allocated_tres"]
        if state in backend.TERMINAL:
            job["ended_at"] = now()

    def sync(self, job):
        local = Path(job["local_work_dir"])
        logs = self.log_directory(job)
        logs.mkdir(parents=True, exist_ok=True)
        remote = job["target"].get("host")
        terminal = job["execution_state"] in backend.TERMINAL
        required = job["required_artifacts"] if terminal else []
        names = required
        if job["channel"] == "scnet_mcp":
            names = [name for name in required if name in job.get("backend_artifacts", [])]
        logs_ok = True
        artifacts_ok = True
        if remote:
            pending = names if job["sync_status"] != "complete" else []
            for name in ["logs/", *pending]:
                destination = logs if name == "logs/" else scoped(local, name)
                destination.parent.mkdir(parents=True, exist_ok=True)
                source = f"{remote}:{job['target']['work_dir'].rstrip('/')}/{name}"
                receiver = destination if name == "logs/" else destination.parent
                result = backend.command({}, ["rsync", "-rt", "--partial-dir=.onescience-partial",
                                               "--protect-args", "-e", "ssh -o BatchMode=yes", source,
                                               str(receiver) + "/"])
                transferred = result is not None and result.returncode == 0
                if name == "logs/":
                    logs_ok = transferred
                else:
                    artifacts_ok = artifacts_ok and transferred
        files = {}
        identity = job["identity"] or {}
        prefixes = {job["marker"], identity.get("job_id"), identity.get("platform_task_id")}
        for path in logs.iterdir():
            if path.is_file() and not path.is_symlink():
                if any(prefix and path.name.startswith(f"{prefix}.") for prefix in prefixes) or path.name in {
                    "stdout.log", "stderr.log"
                }:
                    signature = self.file_signature(path)
                    if signature:
                        filename = str(path.relative_to(self.root)) if "local_log_dir" in job else str(Path("logs") / path.name)
                        files[filename] = {
                            "file_identity": signature[:2], "offset": signature[2]
                        }
        job["logs"] = files
        job["log_state"] = "partial" if not logs_ok else ("ready" if files else "not_ready")
        if terminal:
            job["artifacts"] = [name for name in names
                                if (signature := self.file_signature(scoped(local, name)))
                                and signature != job["artifact_baseline"].get(name)]
            job["sync_status"] = "complete" if artifacts_ok and set(job["artifacts"]) == set(required) else "partial"

    def log_directory(self, job):
        if "local_log_dir" in job:
            return scoped(self.root, job["local_log_dir"])
        if self.path.parent.parent != self.legacy_step:
            return scoped(self.path.parent, "logs")
        return scoped(Path(job["local_work_dir"]), "logs")

    def refresh(self, job):
        if job["submission_state"] in {"prepared", "rejected"}:
            return job, False
        if job["channel"] == "scnet_mcp":
            return job, False
        if job["execution_state"] not in backend.TERMINAL:
            self.update(job, backend.observe(job))
            self.save(job)
        if (job.get("campaign_limit_minutes") and job["execution_state"] in backend.TERMINAL
                and job.get("campaign_actual_cost") is None):
            job["campaign_actual_cost"] = backend.campaign_elapsed(job)
        if job["sync_status"] != "complete" or job["log_state"] == "partial":
            self.sync(job)
        self.save(job)
        return job, False

    def observe(self):
        with self.lock():
            return self.refresh(self.load())

    def cancel(self):
        with self.lock():
            job, _ = self.refresh(self.load())
            if job["execution_state"] in backend.TERMINAL or job["cancel_requested"] or not job["identity"]:
                return job, False
            if job["channel"] == "scnet_mcp":
                job["cancel_requested"] = True
                self.save(job)
                return job, True
            if job["execution_state"] in {"pending", "running"} and backend.cancel(job):
                job["cancel_requested"] = True
                self.save(job)
            return self.refresh(job)

    def record(self, observation):
        with self.lock():
            job = self.load()
            if job["channel"] != "scnet_mcp" or job["submission_state"] == "prepared":
                raise ValueError("external receipts require a reserved SCnet attempt")
            if observation.get("target") != job["target"]:
                raise ValueError("external receipt target differs from original target")
            if observation.get("source") != job["target"]["provider"]:
                raise ValueError("external receipt must identify the bound provider")
            if observation.get("marker") != job["marker"]:
                raise ValueError("external receipt must carry the reserved submission marker")
            identity = observation.get("identity")
            if observation.get("submission_state") == "rejected":
                evidence = observation.get("rejection_evidence")
                if job["identity"] or identity or not isinstance(evidence, str) or not evidence.strip():
                    raise ValueError("submission rejection requires evidence and an unbound attempt")
                job["submission_state"] = "rejected"
                job["status_source"] = observation["source"]
                job["rejection_evidence"] = evidence
                self.save(job)
                return job, False
            if job["submission_state"] == "rejected":
                raise ValueError("provider rejected this attempt")
            if identity is not None:
                external_identity(identity, job["target"])
            self.update(job, observation)
            if identity and identity == job["identity"]:
                paths = [relative_output(path) for path in observation.get("synced_artifacts", [])]
                job["backend_artifacts"] = sorted(set(job.get("backend_artifacts", []) + paths))
                self.save(job)
                self.sync(job)
            self.save(job)
            return job, False

    def view(self, job, permit=False):
        rejected = job["submission_state"] == "rejected"
        terminal = rejected or job["execution_state"] in backend.TERMINAL
        waiting = not terminal or job["execution_state"] == "succeeded" and job["sync_status"] != "complete"
        reference = {**self.key, "owner": job["owner"],
                     "job_record_path": str(self.path.relative_to(self.root)),
                     "resume_manifest_path": job["resume_manifest_path"], "next_action": "observe"}
        evidence = {"execution_channel": job["channel"], "submission_target": job["target"],
                    "submission_state": job["submission_state"], "execution_state": job["execution_state"],
                    "exit_code": job["exit_code"], "status_source": job["status_source"],
                    "log_state": job["log_state"], "sync_status": job["sync_status"],
                    "identity": job["identity"], "synced_logs": sorted(job["logs"]),
                    "local_log_dir": str(self.log_directory(job))}
        for field in ("requested_resources", "allocated_tres"):
            if field in job:
                evidence[field] = job[field]
        limit = job.get("campaign_limit_seconds") or 60 * job.get("campaign_limit_minutes", 0)
        if limit:
            evidence["campaign_budget"] = {**job["budget"]["campaign"],
                                           "applied_wall_seconds": limit,
                                           "actual_cost": job.get("campaign_actual_cost")}
        if job["identity"]:
            if job_id := job["identity"].get("job_id"):
                evidence["job_id"] = job_id
            if task_id := job["identity"].get("platform_task_id"):
                evidence["task_id"] = task_id
        observation = {"runtime": evidence, "job_record_path": reference["job_record_path"],
                       "summary": f"{job['execution_state']} ({job['sync_status']})",
                       "completed": job["artifacts"],
                       "missing": sorted(set(job["required_artifacts"]) - set(job["artifacts"])),
                       "risks": [], "next_recommendation": None}
        if rejected:
            observation["submission_rejection"] = job["rejection_evidence"]
        if waiting and job["submission_state"] != "prepared":
            observation["in_flight_job"] = reference
            observation["next_recommendation"] = "observe"
        return {"execution_result": {**self.key, "execution_skill": "onescience-runtime",
                                     "status": "partial" if waiting else
                                     ("success" if job["execution_state"] == "succeeded" else "failed"),
                                     "result_identity": "not_a_result",
                                     "result_identity_basis": "Runtime execution and collection evidence",
                                     "observation": observation, "events": [],
                                     "failure_category": ("platform" if rejected else "unknown")
                                     if terminal and not waiting and job["execution_state"] != "succeeded" else None,
                                     "artifacts": {name: str(Path(job["local_work_dir"]) / name)
                                                   for name in job["artifacts"]}},
                "marker": job["marker"], "target": job["target"], "job_name": job["job_name"],
                "backend_action_permitted": permit}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["submit_and_wait", "submit_only", "observe", "wait", "cancel", "record"])
    parser.add_argument("--workspace", required=True, type=Path)
    parser.add_argument("--task-id", required=True)
    parser.add_argument("--step-id", required=True)
    parser.add_argument("--attempt", required=True, type=int)
    parser.add_argument("--input", type=Path, help="submission spec or external receipt JSON")
    parser.add_argument("--wait-seconds", type=float, default=45)
    args = parser.parse_args()
    if args.attempt < 1 or not 0 <= args.wait_seconds <= 60:
        parser.error("attempt must be positive and wait-seconds must be between 0 and 60")
    try:
        journal = Journal(args.workspace, args.task_id, args.step_id, args.attempt)
        if args.action in {"submit_only", "submit_and_wait", "record"}:
            if not args.input:
                parser.error("--input is required for submission or an external receipt")
            data = read(args.input)
            job, permit = journal.record(data) if args.action == "record" else journal.submit(data)
        elif args.action == "cancel":
            job, permit = journal.cancel()
        else:
            job, permit = journal.observe()
        result = journal.view(job, permit)
        if args.action in {"wait", "submit_and_wait"} and job["channel"] != "scnet_mcp":
            deadline = time.monotonic() + args.wait_seconds
            while "in_flight_job" in result["execution_result"]["observation"] and time.monotonic() < deadline:
                time.sleep(min(1, max(0, deadline - time.monotonic())))
                job, permit = journal.observe()
                result = journal.view(job, permit)
        print(json.dumps(result, ensure_ascii=False))
        return 0
    except (KeyError, ValueError, TypeError, OSError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

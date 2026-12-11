"""Native runtime adapters. The caller owns routing and preflight."""
import json
import os
from pathlib import Path, PurePosixPath
import re
import shlex
import subprocess
import sys
import threading


TERMINAL = {"succeeded", "failed", "cancelled", "preempted", "timed_out"}
SLURM_TERMINAL = {
    "COMPLETED": "succeeded", "CANCELLED": "cancelled", "PREEMPTED": "preempted",
    "TIMEOUT": "timed_out", "FAILED": "failed", "OUT_OF_MEMORY": "failed",
    "NODE_FAIL": "failed", "BOOT_FAIL": "failed", "DEADLINE": "failed",
    "REVOKED": "failed", "SPECIAL_EXIT": "failed",
}
SLURM_PENDING = {"PENDING", "CONFIGURING", "REQUEUED", "REQUEUE_FED", "REQUEUE_HOLD"}
SLURM_ACTIVE = {"RUNNING", "COMPLETING", "SUSPENDED", "RESIZING", "STAGE_OUT", "STOPPED"}


class SubmissionRejected(Exception):
    """The provider explicitly rejected the submission before creating a job."""


PROCESS = r'''
import json, math, os, signal, subprocess, sys, time
from pathlib import Path

def identity(pid):
    try:
        stat = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
        if stat[0] in {"Z", "X"}:
            return None
        return {"pid": pid, "start": stat[19], "boot": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}
    except (OSError, IndexError):
        return None

def write(path, value):
    temp = path.with_suffix(".tmp")
    with temp.open("w") as stream:
        json.dump(value, stream)
        stream.flush()
        os.fsync(stream.fileno())
    temp.replace(path)

action, directory = sys.argv[1:3]
directory = Path(directory)
start = directory / "start.json"
exit_file = directory / "exit.json"
if action == "run":
    pid = os.getpid()
    process = identity(pid)
    if not process or os.getpgrp() != pid:
        sys.exit("direct supervisor requires Linux /proc and a dedicated process group")
    cancelled = []
    limit = (int(sys.argv[4]) or None) if len(sys.argv) > 4 else None
    child = None

    def cancel(*_):
        cancelled.append(True)
        if limit and child is not None:
            try:
                os.killpg(child.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass

    signal.signal(signal.SIGTERM, cancel)
    write(start, process)
    code = 143
    started = time.monotonic()
    try:
        if not cancelled:
            argv = json.loads(sys.argv[5]) if len(sys.argv) > 5 else ["bash", "--", sys.argv[3]]
            if limit:
                argv = ["timeout", "--signal=KILL", f"{limit}s", *argv]
            child = subprocess.Popen(argv, start_new_session=bool(limit))
            if cancelled:
                if limit:
                    cancel()
                else:
                    try:
                        child.terminate()
                    except ProcessLookupError:
                        pass
            code = child.wait()
    except OSError:
        code = 127
        raise
    finally:
        elapsed = time.monotonic() - started
        status = "succeeded" if code == 0 else "failed"
        if cancelled:
            status = "cancelled"
        elif limit and elapsed >= limit and code in (-signal.SIGKILL, 137):
            status = "timed_out"
        result = {"execution_state": status, "exit_code": code, "identity": process}
        if limit:
            result["campaign_actual_cost"] = math.ceil(elapsed)
        write(exit_file, result)
else:
    if not start.is_file():
        print("{}")
        sys.exit(0)
    process = json.loads(start.read_text())
    if exit_file.is_file():
        result = json.loads(exit_file.read_text())
        if result.get("identity") == process:
            print(json.dumps(result))
            sys.exit(0)
    alive = identity(process["pid"]) == process
    if action == "cancel":
        if not alive or os.getpgid(process["pid"]) != process["pid"]:
            sys.exit("direct process identity no longer matches")
        os.killpg(process["pid"], signal.SIGTERM)
    print(json.dumps({"identity": process, "execution_state": "running" if alive else "unknown"}))
'''


def command(target, argv, *, stdin=None, cwd=False):
    if target.get("host"):
        invocation = shlex.join(argv)
        if cwd:
            invocation = "cd " + shlex.quote(target["work_dir"]) + " && " + invocation
        argv = ["ssh", "-o", "BatchMode=yes"]
        if target.get("ssh_port"):
            argv.extend(["-p", str(target["ssh_port"])])
        if target.get("ssh_identity_file"):
            argv.extend(["-i", target["ssh_identity_file"]])
        argv.extend([target["host"], invocation])
    try:
        return subprocess.run(
            argv, input=stdin, text=True, capture_output=True, timeout=25,
            cwd=target["work_dir"] if cwd and not target.get("host") else None,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None


def directory(job):
    target = job["target"]
    return str(PurePosixPath(target["work_dir"]) / ".onescience-jobs" / job["marker"])


def prepare(job):
    target = job["target"]
    if policy := job.get("task_filesystem"):
        control = r"""
import pathlib, sys
root = pathlib.Path(sys.argv[1]).resolve(strict=True)
assert root == pathlib.Path(sys.argv[1]), "task filesystem root must be canonical"
for name in sys.argv[2:]:
    path = pathlib.Path(name).absolute()
    resolved = path.resolve()
    if (resolved != root and root not in resolved.parents) or resolved != path:
        raise ValueError("job path escapes the workspace or traverses a symbolic link")
"""
        verified = command(target, ["python3", "-I", "-c", control, policy["write_root"],
                                    target["work_dir"], directory(job), log_path(job), target["script"]], cwd=True)
        if not verified or verified.returncode:
            raise ValueError("task job paths failed filesystem boundary validation")
    ready = command(target, ["mkdir", "-p", directory(job), log_path(job)], cwd=True)
    script = command(target, ["cat", "--", target["script"]], cwd=True)
    if not ready or ready.returncode or not script or script.returncode:
        raise ValueError("job work directory or rendered script unavailable")
    if not script.stdout.strip():
        raise ValueError("rendered script is empty")
    return script.stdout


def slurm_directives(script):
    for line in script.splitlines():
        stripped = line.strip()
        if stripped.startswith("#SBATCH "):
            yield stripped
        elif stripped and not stripped.startswith("#"):
            break


def campaign_limit_minutes(script, maximum):
    minutes = maximum // 60
    allowed = {"-p", "--partition", "-N", "--nodes", "--gres", "--cpus-per-task", "--ntasks-per-node",
               "-J", "--job-name", "--mem", "-o", "--output", "-e", "--error", "--exclusive"}
    for directive in slurm_directives(script):
        words = shlex.split(directive.removeprefix("#SBATCH "), comments=True)
        if not words:
            continue
        option, separator, argument = words[0].partition("=")
        arguments = [argument, *words[1:]] if separator else words[1:]
        if option in {"--time", "-t"}:
            match = re.fullmatch(r"(?:(\d+)-)?(\d+):([0-5]\d):([0-5]\d)", arguments[0]) if len(arguments) == 1 else None
            if not match:
                raise ValueError("campaign Slurm time limit must use [days-]HH:MM:SS")
            days, hours, requested, _ = (int(value or 0) for value in match.groups())
            minutes = min(minutes, days * 1440 + hours * 60 + requested)
        elif option not in allowed or len(arguments) != (0 if option == "--exclusive" else 1) or any(
            value.startswith("-") or value == ":" for value in arguments
        ):
            raise ValueError(f"unsupported Slurm directive for campaign budget: {option}")
    if minutes < 1:
        raise ValueError("campaign budget cannot enforce a positive whole-minute Slurm time limit")
    return minutes


def campaign_elapsed(job):
    if not job["identity"]:
        return None
    job_id = job["identity"]["job_id"]
    query = ["sacct", *slurm_flags(job), "-n", "-P", "-X", "-j", job_id,
             "-o", "JobIDRaw,State,ElapsedRaw,JobName%128"]
    matches = [row for row in rows(command(job["target"], query))
               if len(row) == 4 and row[0] == job_id and row[3] == job["job_name"]
               and row[1] and row[1].split()[0].rstrip("+") in SLURM_TERMINAL and row[2].isdigit()]
    return int(matches[0][2]) if len(matches) == 1 else None


def log_path(job):
    if job["target"].get("host"):
        return "logs"
    return job.get("local_log_dir", "logs")


def isolated_command(job, argv):
    policy = job.get("task_filesystem")
    if policy is None:
        return argv
    source = Path(__file__).with_name("task_filesystem.py").read_text(encoding="utf-8")
    python = sys.executable if job["channel"] == "local_direct" else "/usr/bin/python3"
    return [python, "-I", "-c", source, "--policy", json.dumps(policy), "--cwd",
            job["target"]["work_dir"], "--", *argv]


def check_isolated_submission(job, script):
    if "task_filesystem" not in job:
        return
    if job["channel"] == "scnet_mcp":
        raise ValueError("SCNet requires a provider that enforces the task filesystem policy")
    if job["channel"].endswith("slurm"):
        allowed = {"-p", "--partition", "-N", "--nodes", "--gres", "--cpus-per-task", "--ntasks-per-node",
                   "-J", "--job-name", "--mem", "-o", "--output", "-e", "--error", "--exclusive", "--time", "-t"}
        for directive in slurm_directives(script):
            words = shlex.split(directive.removeprefix("#SBATCH "), comments=True)
            if not words:
                continue
            option, separator, argument = words[0].partition("=")
            args = [argument, *words[1:]] if separator else words[1:]
            if option not in allowed or len(args) != (0 if option == "--exclusive" else 1) or any(
                value.startswith("-") or value == ":" for value in args
            ):
                raise ValueError(f"unsupported Slurm directive for isolated task: {option}")
            if option in {"-N", "--nodes"} and args != ["1"]:
                raise ValueError("multi-node Slurm requires a launcher that isolates every worker")
    if job["channel"].endswith("direct"):
        probe = command(job["target"], isolated_command(job, ["/usr/bin/true"]), cwd=True)
        if not probe or probe.returncode:
            detail = probe.stderr.strip() if probe else "probe could not start"
            raise ValueError(f"task filesystem isolation unavailable: {detail}")


def submit(job, script):
    target = job["target"]
    marker = job["marker"]
    workload = isolated_command(job, ["/bin/bash", "--", target["script"]])
    if job["channel"].endswith("direct"):
        args = ["python3" if target.get("host") else sys.executable, "-c", PROCESS,
                "run", directory(job), target["script"], str(job.get("campaign_limit_seconds") or 0), json.dumps(workload)]
        stdout = f"{log_path(job)}/{marker}.out"
        stderr = f"{log_path(job)}/{marker}.err"
        if target.get("host"):
            launch = f"nohup setsid {shlex.join(args)} </dev/null >{stdout} 2>{stderr} &"
            command(target, ["sh", "-c", launch], cwd=True)
        else:
            work = Path(target["work_dir"])
            with (work / stdout).open("xb") as out, (work / stderr).open("xb") as err:
                child = subprocess.Popen(args, cwd=work, stdout=out, stderr=err,
                                         stdin=subprocess.DEVNULL, start_new_session=True)
                threading.Thread(target=child.wait, daemon=True).start()
        return None
    # Keep scheduler directives from the rendered template and run the original script.
    limit = job.get("campaign_limit_minutes")
    launch = shlex.join(workload)
    if limit:
        launch = f"timeout --signal=KILL {limit * 60}s {launch}"
    receipt = shlex.quote(f"{directory(job)}/exit")
    wrapper = "\n".join([
        "#!/bin/bash", *slurm_directives(script), launch,
        "status=$?",
        f"printf '%s|%s\\n' \"$SLURM_JOB_ID\" \"$status\" > {receipt}.tmp && mv -- {receipt}.tmp {receipt}",
        'exit "$status"', "",
    ])
    submit_args = ["sbatch", *slurm_flags(job), "--parsable", f"--job-name={job['job_name']}", f"--comment={marker}"]
    if job.get("slurm_partition"):
        submit_args.append(f"--partition={job['slurm_partition']}")
    if "local_log_dir" in job:
        submit_args.extend([f"--output={log_path(job)}/%j.out", f"--error={log_path(job)}/%j.err"])
    if limit:
        submit_args.extend([f"--time={limit}", "--no-requeue"])
    if "task_filesystem" in job:
        submit_args.extend(["--nodes=1", "--input=/dev/null"])
    if limit or "task_filesystem" in job or job.get("slurm_partition"):
        submit_args = ["bash", "-c", 'for option in "${!SBATCH_@}"; do unset "$option"; done; exec "$@"',
                       "oneskills-sbatch", *submit_args]
    reply = command(target, submit_args, stdin=wrapper, cwd=True)
    if reply and reply.returncode == 0:
        match = re.fullmatch(r"(\d+)(?:;([A-Za-z0-9_.-]+))?", reply.stdout.strip())
        if match:
            return {"job_id": match[1], "cluster": match[2]}
    if reply and reply.returncode > 0:
        for line in reply.stderr.splitlines():
            prefix = "sbatch: error: Batch job submission failed: "
            if line.startswith(prefix) and line[len(prefix):] in {
                "Invalid partition name specified", "Invalid account or account/partition combination specified",
                "Requested node configuration is not available", "Invalid time limit (missing or exceeds some limit)",
                "Invalid generic resource (gres) specification",
            }:
                raise SubmissionRejected(line)


def slurm_flags(job):
    cluster = (job["identity"] or {}).get("cluster") or job["target"].get("cluster")
    return [f"--clusters={cluster}"] if cluster else []


def rows(reply):
    if not reply or reply.returncode:
        return []
    return [line.strip().split("|") for line in reply.stdout.splitlines() if line.strip()]


def slurm_observe(job):
    target = job["target"]
    identity = job["identity"]
    flags = slurm_flags(job)
    queue = ["squeue", *flags, "-h", "-o", "%i|%T|%128j"]
    accounting = ["sacct", *flags, "-n", "-P", "-X", "-o", "JobIDRaw,State,ExitCode,JobName%128,AllocTRES%256"]
    effective_id = identity and identity["job_id"]
    if effective_id:
        queue.extend(["-j", effective_id])
        accounting.extend(["-j", effective_id])
    else:
        queue.extend(["-n", job["job_name"]])
        accounting.extend(["--name", job["job_name"], "--starttime", job["lookup_start"]])
    active = [row for row in rows(command(target, queue))
              if len(row) == 3 and row[0].isdigit() and row[2] == job["job_name"]
              and (not effective_id or row[0] == effective_id)]
    if effective_id and len(active) == 1 and active[0][1] in SLURM_ACTIVE | SLURM_PENDING:
        state = "pending" if active[0][1] in SLURM_PENDING else "running"
        return {"identity": identity, "execution_state": state, "source": "squeue"}
    history = [row for row in rows(command(target, accounting))
               if len(row) in {4, 5} and row[0].isdigit() and row[3] == job["job_name"]
               and (not effective_id or row[0] == effective_id)]
    ids = {row[0] for row in active + history}
    if len(ids) == 1 and not identity:
        identity = {"job_id": ids.pop(), "cluster": target.get("cluster")}
    if identity:
        relevant = [row for row in history if row[0] == identity["job_id"]]
        if len(relevant) == 1:
            _, raw_state, exit_field, _, *tres = relevant[0]
            state = SLURM_TERMINAL.get(raw_state.split()[0].rstrip("+")) if raw_state else None
            match = re.fullmatch(r"(\d+):(\d+)", exit_field)
            if state and (state != "succeeded" or match):
                code = (int(match[1]) or -int(match[2])) if match else None
                if state == "succeeded" and code != 0:
                    state = "failed"
                result = {"identity": identity, "execution_state": state, "source": "sacct",
                          "exit_code": code, "raw_state": raw_state}
                if tres and tres[0]:
                    result["allocated_tres"] = dict(item.split("=", 1) for item in tres[0].split(",") if "=" in item)
                return result
        for job_id, raw_state, _ in active:
            if job_id == identity["job_id"] and raw_state in SLURM_ACTIVE | SLURM_PENDING:
                state = "pending" if raw_state in SLURM_PENDING else "running"
                return {"identity": identity, "execution_state": state, "source": "squeue"}
    receipt = command(target, ["cat", "--", f"{directory(job)}/exit"])
    match = re.fullmatch(r"(\d+)\|(\d+)", receipt.stdout.strip()) if receipt and not receipt.returncode else None
    if match and (not effective_id or effective_id == match[1]) and (not ids or ids == {match[1]} or effective_id):
        code = int(match[2])
        return {"identity": identity or {"job_id": match[1], "cluster": target.get("cluster")},
                "execution_state": "succeeded" if code == 0 else "failed",
                "source": "exit_receipt", "exit_code": code}
    return {"identity": identity, "execution_state": "unknown", "source": "slurm_lookup"}


def direct_control(job, action):
    target = job["target"]
    reply = command(target, ["python3" if target.get("host") else sys.executable, "-c",
                             PROCESS, action, directory(job)])
    if reply and not reply.returncode:
        try:
            result = json.loads(reply.stdout)
            if not job["identity"] or result.get("identity") == job["identity"]:
                return {**result, "source": "direct_receipt"}
        except (ValueError, TypeError):
            pass
    return {"execution_state": "unknown", "source": "direct_receipt"}


def observe(job):
    return direct_control(job, "observe") if job["channel"].endswith("direct") else slurm_observe(job)


def cancel(job):
    if job["channel"].endswith("direct"):
        return direct_control(job, "cancel").get("execution_state") == "running"
    reply = command(job["target"], ["scancel", *slurm_flags(job), job["identity"]["job_id"]])
    return bool(reply and not reply.returncode)

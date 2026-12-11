#!/usr/bin/env python3
"""Discover a target Conda environment and persist its task-local binding."""

import argparse
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


PROBE = r"""
import importlib
from importlib import metadata
import json
import os
import re
import sys

def check_dependencies(modules):
    installed_packages = {}
    for package in ("onescience", "torch"):
        try:
            installed_packages[package] = metadata.version(package)
        except metadata.PackageNotFoundError:
            return {"status": "missing", "missing_package": package}
    login_libraries = json.loads(os.environ.get("ONESCIENCE_PROBE_LOGIN_LIBRARIES", "[]"))
    deferred = []
    for module in modules:
        if module in installed_packages:
            continue
        try:
            importlib.import_module(module)
        except Exception as exc:
            missing = re.match(r"^([^/:\s]+): cannot open shared object file\b", str(exc))
            if isinstance(exc, (ImportError, OSError)) and missing and missing[1] in login_libraries:
                deferred.append({"module": module, "missing_library": missing[1]})
                continue
            return {"status": "failed", "error": f"{module}: {type(exc).__name__}: {exc}"}
    evidence = {"status": "success", "installed_packages": installed_packages}
    if deferred:
        evidence["deferred_imports"] = deferred
    return evidence

modules = sys.argv[1:]
result = {"prefix": sys.prefix, "python": sys.executable, "modules": modules}
result.update(check_dependencies(modules))
print("ONESCIENCE_ENVIRONMENT=" + json.dumps(result))
"""
PROBE_MARKER = "ONESCIENCE_ENVIRONMENT="


def conda_prefixes(conda, preferred, required, envs_dirs=()):
    if required and Path(required).is_absolute():
        prefix = Path(required).resolve()
        return [prefix] if (prefix / "conda-meta").is_dir() else []
    if required == "base":
        result = subprocess.run([conda, "info", "--base"], capture_output=True, text=True, timeout=30)
        if result.returncode or not result.stdout.strip():
            raise ValueError(f"Conda base lookup failed: {result.stderr.strip()}")
        return [Path(result.stdout.strip()).resolve()]

    listed = subprocess.run([conda, "env", "list", "--json"], capture_output=True, text=True, timeout=30)
    if listed.returncode:
        raise ValueError(f"Conda environment listing failed: {listed.stderr.strip()}")
    active = os.environ.get("CONDA_PREFIX")
    active_prefix = Path(active).resolve() if active else None
    preferred_prefix = Path(preferred).resolve() if preferred and Path(preferred).is_absolute() else None
    prefixes = [Path(prefix) for prefix in json.loads(listed.stdout)["envs"]]
    for prefix in (active_prefix, preferred_prefix):
        if prefix is not None and (prefix / "conda-meta").is_dir():
            prefixes.append(prefix)
    for directory in envs_dirs:
        root = Path(directory)
        if not root.is_absolute():
            raise ValueError(f"Conda environment directory must be absolute: {root}")
        prefixes.extend(prefix for prefix in root.iterdir() if (prefix / "conda-meta").is_dir())
    if required:
        prefixes = [prefix for prefix in prefixes if prefix.name == required]
    return sorted({prefix.resolve() for prefix in prefixes}, key=lambda prefix: (
        prefix != preferred_prefix and prefix.name != preferred, prefix != active_prefix, str(prefix),
    ))


def probe_python(command, prefix, modules, login_libraries=()):
    try:
        check = subprocess.run(
            [*command, "-B", "-c", PROBE, *modules],
            capture_output=True, text=True, timeout=30,
            env={**os.environ, "ONESCIENCE_PROBE_LOGIN_LIBRARIES": json.dumps(login_libraries)},
        )
        evidence = next((json.loads(line.removeprefix(PROBE_MARKER)) for line in check.stdout.splitlines()
                         if line.startswith(PROBE_MARKER)), None)
        if check.returncode or not evidence:
            raise ValueError(check.stderr.strip()[-600:] or "No interpreter evidence")
        if Path(evidence["prefix"]).resolve() != prefix:
            raise ValueError("Python used a different environment prefix")
        return evidence
    except subprocess.TimeoutExpired:
        return {"status": "failed", "error": "Python environment probe timed out"}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {"status": "failed", "error": str(exc)}


def owned_by_user(prefix, uid):
    try:
        return uid is not None and prefix.stat().st_uid == uid
    except OSError:
        return False


def probe_environment(site_config_sha256, preferred, imports, *, required=None, include_current=False,
                      envs_dirs=(), login_libraries=()):
    modules = list(dict.fromkeys(["onescience", "torch", *imports]))
    checked, failures = [], []
    current = None
    current_prefix = Path(sys.prefix).resolve()
    if include_current and not required and not (current_prefix / "conda-meta").is_dir():
        checked.append(str(current_prefix))
        evidence = probe_python([sys.executable], current_prefix, modules, login_libraries)
        if evidence["status"] == "success":
            current = evidence
        elif evidence["status"] == "failed":
            failures.append({"prefix": str(current_prefix), "error": evidence["error"]})

    conda = os.environ.get("CONDA_EXE") or shutil.which("conda")
    prefixes = conda_prefixes(conda, preferred, required, envs_dirs) if conda else []
    uid = os.geteuid() if hasattr(os, "geteuid") else None
    compatible = []
    for prefix in prefixes:
        try:
            has_python = any((prefix / path).is_file() for path in ("bin/python", "python.exe"))
        except OSError as exc:
            failures.append({"prefix": str(prefix), "error": str(exc)})
            continue
        if not has_python:
            continue
        checked.append(str(prefix))
        evidence = probe_python(
            [conda, "run", "--prefix", str(prefix), "python", "-I"], prefix, modules, login_libraries,
        )
        if evidence["status"] == "failed":
            failures.append({"prefix": str(prefix), "error": evidence["error"]})
        elif evidence["status"] == "success":
            compatible.append((prefix, evidence))

    owned = [(prefix, evidence) for prefix, evidence in compatible if owned_by_user(prefix, uid)]
    candidates = owned or compatible
    if len(candidates) == 1:
        prefix, evidence = candidates[0]
        activation = 'eval "$(' + shlex.quote(conda) + ' shell.bash hook)" && conda activate '
        return {
            "status": "success", "site_config_sha256": site_config_sha256, "probe": evidence,
            "conda": {"enabled": True, "env_name": prefix.name, "env_prefix": evidence["prefix"],
                      "activate_script": activation + shlex.quote(str(prefix))},
        }
    if candidates:
        return {
            "status": "needs_selection", "site_config_sha256": site_config_sha256,
            "next_action": "choose_conda_environment",
            "candidates": [{"env_name": prefix.name, "env_prefix": str(prefix)} for prefix, _ in candidates],
        }
    if current is not None:
        return {"status": "success", "site_config_sha256": site_config_sha256, "probe": current,
                "conda": {"enabled": False, "python_executable": current["python"]}}
    if failures:
        return {"status": "failed", "reason": "environment_probe_failed", "failures": failures,
                "checked_prefixes": checked}
    return {"status": "missing", "reason": "no_compatible_conda_environment" if conda else "conda_not_found",
            "checked_prefixes": checked}


def runsite_helpers():
    directory = Path(__file__).resolve().parents[2] / "onescience-runsite" / "scripts"
    if str(directory) not in sys.path:
        sys.path.insert(0, str(directory))
    import auto_runsite
    return auto_runsite


def run_remote(task_dir, script, timeout, resume_target, resume_phase):
    runsite_helpers()
    from ssh_config import installer_ssh_connection, run_installer_ssh

    config_path = task_dir / ".onescience" / "onescience.json"
    try:
        config = json.loads(config_path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        config = {}
    runtime = config.get("runtime") or {}
    profile = runtime.get("execution_profile") or {}
    if profile.get("run_site") == "local":
        raise ValueError("This task is configured for local execution.")
    target = (runtime.get("shared_roots") or {}).get("target_identity")
    handoff = {"purpose": "installer_ssh", "task_dir": str(task_dir), "config_path": str(config_path),
               "resume_target": resume_target, "resume_phase": resume_phase}
    if target:
        handoff["target_identity"] = target
    try:
        connection = installer_ssh_connection(runtime.get("ssh"))
        if target and connection.get("target_identity") not in (None, target):
            raise ValueError("The saved SSH connection belongs to a different task target.")
    except (TypeError, ValueError) as exc:
        return {**handoff, "status": "partial", "next_action": "onescience-runsite",
                "blocking_reason": "installer_ssh_config_missing", "detail": str(exc)}
    try:
        result = run_installer_ssh(connection, script, timeout)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        return {**handoff, "status": "partial", "next_action": "onescience-runsite",
                "blocking_reason": "installer_ssh_connection_failed", "detail": str(exc)}
    if result.returncode == 255:
        return {**handoff, "status": "partial", "next_action": "onescience-runsite",
                "blocking_reason": "installer_ssh_connection_failed", "detail": result.stderr.strip()[-600:]}
    return result


def probe_program(args):
    command = ["python3", "-", "probe", "--site-config-sha256", args.site_config_sha256 or ""]
    if args.prefer:
        command.extend(["--prefer", args.prefer])
    if args.require_env:
        command.extend(["--require-env", args.require_env])
    if args.include_current:
        command.append("--include-current")
    for directory in args.envs_dirs:
        command.extend(["--envs-dir", directory])
    for library in args.login_libraries:
        command.extend(["--defer-login-library", library])
    for module in args.imports:
        command.extend(["--import", module])
    source = Path(__file__).read_text(encoding="utf-8")
    return f"set -e\n{args.setup or ''}\n{shlex.join(command)} <<'ONESCIENCE_PROBE_SOURCE'\n{source}\nONESCIENCE_PROBE_SOURCE\n"


def read_runsite(site, task_dir):
    directory = task_dir / ".onescience"
    config_path = directory / "onescience.json"
    receipt_path = directory / "runsite_result.json"
    receipt = json.loads(receipt_path.read_text(encoding="utf-8"))
    site.verify_handoff(receipt, task_dir, config_path)
    request = json.loads((directory / "runsite_request.json").read_text(encoding="utf-8"))
    if site.json_digest(request) != receipt.get("request_sha256"):
        raise ValueError("Runsite request does not match the saved receipt")
    return config_path, receipt_path, receipt


def verify_environment(site, task_dir):
    config_path, runsite_path, runsite = read_runsite(site, task_dir)
    installer_path = config_path.parent / "environment" / "installer_result.json"
    installer = json.loads(installer_path.read_text(encoding="utf-8"))
    conda = site.load_config(config_path)["runtime"].get("conda")
    if (installer.get("status") != "success"
            or installer.get("config_path") != str(config_path)
            or installer.get("site_config_sha256") != runsite["config_sha256"]
            or installer.get("runsite_request_sha256") != runsite["request_sha256"]
            or conda != installer.get("conda") or not conda):
        raise ValueError("Installed environment does not match the current Runsite and onescience.json")
    return {
        "binding": {
            "config_path": str(config_path), "runsite_receipt_path": str(runsite_path),
            "installer_receipt_path": str(installer_path), "target_identity": runsite["target_identity"],
            "execution_profile": runsite["execution_profile"], "site_config_sha256": runsite["config_sha256"],
            "runsite_request_sha256": runsite["request_sha256"],
            "conda_sha256": site.json_digest(conda),
        },
        "execution_target": runsite["execution_target"], "site_facts": runsite["site_facts"],
    }


def bind_environment(site, task_dir, report):
    config_path, _, runsite = read_runsite(site, task_dir)
    if report.get("status") != "success" or report.get("site_config_sha256") != runsite["config_sha256"]:
        raise ValueError("A successful environment probe for the current Runsite is required")
    conda = report["conda"]
    evidence = report["probe"]
    if (evidence.get("status") != "success" or "onescience" not in evidence["modules"]
            or not Path(evidence["python"]).is_absolute()):
        raise ValueError("Environment probe lacks verified Python and OneScience information")
    if conda.get("enabled") is True:
        if (conda.get("env_prefix") != evidence["prefix"]
                or not conda.get("env_name")
                or not conda.get("activate_script")):
            raise ValueError("Environment probe lacks the verified Conda name, prefix or activation command")
    elif conda.get("enabled") is not False or conda.get("python_executable") != evidence["python"]:
        raise ValueError("Environment probe lacks the verified current Python executable")
    config = site.load_config(config_path)
    if site.training_config_digest(config) != runsite["config_sha256"]:
        raise ValueError("Runsite changed while binding the environment")
    if config["runtime"].get("conda") != conda:
        config["runtime"]["conda"] = conda
        site.save_config(config_path, config)
    installer_path = config_path.parent / "environment" / "installer_result.json"
    site.write_json(installer_path, {
        **report, "config_path": str(config_path), "runsite_request_sha256": runsite["request_sha256"],
    })
    return verify_environment(site, task_dir)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    probe = commands.add_parser("probe", help="Run on the target site after loading its modules")
    remote_probe = commands.add_parser("probe-remote", help="Send the environment probe to the task's SSH target")
    for command in (probe, remote_probe):
        command.add_argument("--site-config-sha256", required=command is probe)
        command.add_argument("--prefer", help="Order a preferred candidate first without bypassing selection")
        command.add_argument("--require-env", help="Only verify the specified Conda environment name or absolute prefix")
        command.add_argument("--include-current", action="store_true", help="Allow a non-Conda current Python environment")
        command.add_argument("--envs-dir", action="append", dest="envs_dirs", default=[],
                             help="Also discover environments under this configured target directory")
        command.add_argument("--defer-login-library", action="append", dest="login_libraries", default=[],
                             help="SONAME confirmed to require the Slurm compute-node environment")
        command.add_argument("--import", action="append", dest="imports", default=[])
    remote_probe.add_argument("--setup", help="Remote Bash commands that load the task modules and environment")
    remote = commands.add_parser("run-remote", help="Run an Installer shell program using task SSH configuration")
    for command in (remote, remote_probe):
        command.add_argument("--task-dir", type=Path, required=True)
        command.add_argument("--timeout", type=int, help="Optional execution timeout in seconds")
        command.add_argument("--resume-target")
        command.add_argument("--resume-phase")
    remote.add_argument("script", nargs="?", help="Shell program. Read standard input when omitted.")
    for action in ("bind", "verify"):
        command = commands.add_parser(action, help="Run on the controller with the task files")
        command.add_argument("--task-dir", type=Path, required=True)
        if action == "bind":
            command.add_argument("--probe-report", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.action == "probe":
            result = probe_environment(
                args.site_config_sha256, args.prefer, args.imports,
                required=args.require_env, include_current=args.include_current,
                envs_dirs=args.envs_dirs, login_libraries=args.login_libraries,
            )
        elif args.action in {"run-remote", "probe-remote"}:
            if args.timeout is not None and args.timeout < 1:
                raise ValueError("Timeout must be positive.")
            if args.action == "probe-remote":
                script = probe_program(args)
            else:
                script = args.script if args.script is not None else sys.stdin.read()
            result = run_remote(args.task_dir.resolve(strict=True), script + "\n", args.timeout,
                                args.resume_target, args.resume_phase)
            if isinstance(result, subprocess.CompletedProcess):
                sys.stdout.write(result.stdout)
                sys.stderr.write(result.stderr)
                return result.returncode
            print(json.dumps(result, ensure_ascii=False), file=sys.stderr)
            return 1
        else:
            site = runsite_helpers()
            task_dir = args.task_dir.resolve(strict=True)
            if args.action == "bind":
                report = json.loads(args.probe_report.read_text(encoding="utf-8"))
                result = bind_environment(site, task_dir, report)
            else:
                result = verify_environment(site, task_dir)
    except (OSError, ValueError, KeyError, TypeError, ImportError, subprocess.TimeoutExpired) as exc:
        print(json.dumps({"error": str(exc)}, ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

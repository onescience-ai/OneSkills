"""Prepare the task's personal Overlay through the selected site profile."""

import hashlib
import json
from pathlib import Path
import shlex
import subprocess
from uuid import uuid4


LOGIN_EXEMPT_LIBRARIES = ("libmsgpackc.so.2", "libgalaxyhip.so.5")

OVERLAY_IMPORT_PROBE = """
import json
import os
import sys

libraries, exemptions = json.loads(sys.argv[1])
exempted = []
deferred = []
failures = []
for module in sys.argv[3:]:
    try:
        pending = check_import(module, libraries, exemptions)
    except Exception as exc:
        missing = isinstance(exc, ModuleNotFoundError) and exc.name == module
        failures.append({"module": module, "kind": "missing_module" if missing else "import_error",
                         "detail": f"{type(exc).__name__}: {exc}"})
    else:
        if pending and pending.get("reason") == "login_node_library_exemption":
            exempted.append(pending)
        elif pending:
            deferred.append(pending)
print("ONESCIENCE_OVERLAY=" + json.dumps({
    "python": os.path.abspath(sys.executable), "use_overlay": sys.argv[2] == "0",
    "exempted_imports": exempted, "deferred_imports": deferred, "import_failures": failures,
}))
"""


def command_for(argv, name, base, packages=()):
    command = []
    for token in argv:
        if token == "{packages}":
            command.extend(packages)
        else:
            command.append({"{overlay_name}": name, "{base_environment}": base}.get(token, token))
    return shlex.join(command)


def probe_overlay(site, task_dir, *, install=False, allow_base_only=False, packages=(), imports=(), login_libraries=(),
                  required_probe=None):
    from environment_mode import BASE_ACTIVATORS, overlay_activation_command, overlay_module_setup, overlay_shell_setup
    from task_environment import IMPORT_CHECK, read_runsite_snapshot, run_remote

    config_path, _, receipt, config = read_runsite_snapshot(site, task_dir)
    runtime = config["runtime"]
    environment = runtime["environment"]
    if environment.get("mode") != "overlay":
        raise ValueError("the task has no Overlay selection")
    if packages and not install:
        raise ValueError("package installation requires --install")
    if any(not item or item.startswith("-") for item in packages):
        raise ValueError("each --package must be a package specification")
    target = receipt["execution_target"]
    execution = receipt["execution_profile"]
    login_node = (execution["run_site"] == "local" and execution["execution_mode"] == "slurm"
                  and receipt["deployment"] == "login")
    if login_libraries and not login_node:
        raise ValueError("shared libraries can only be deferred on a verified local Slurm login node")
    base, name = environment["base_environment"], environment["overlay_name"]
    facts = {"site_config_sha256": receipt["config_sha256"], "environment_mode": "overlay",
             "environment_selection_sha256": receipt.get("environment_selection_sha256"),
             "runsite_request_sha256": receipt.get("request_sha256")}
    if required_probe is not None and any(required_probe.get(key) != value for key, value in facts.items()):
        raise ValueError("Overlay probe does not match the current Runsite binding")
    profile = environment["overlay_profile"]
    if login_node:
        login_libraries = list(dict.fromkeys([*profile.get("login_libraries", []), *login_libraries]))
    binding = {"account": environment["account"], "base_environment": base,
               "overlay_name": name, "use_overlay": False, "activation_script": BASE_ACTIVATORS[base]}
    previous = runtime.get("overlay") or {}
    revision = None
    installer_path = config_path.parent / "environment" / "installer_result.json"
    if install:
        revision = uuid4().hex
        site.write_json(installer_path, {"status": "partial", "reason": "overlay_install_started",
                                        "overlay_revision": revision,
                                        "environment_selection_sha256": receipt.get("environment_selection_sha256")})
    else:
        if all(previous.get(key) == binding[key] for key in ("account", "base_environment", "overlay_name")):
            revision = previous.get("revision")
        if installer_path.is_file():
            current = json.loads(installer_path.read_text(encoding="utf-8"))
            if (current.get("reason") == "overlay_install_started"
                    and current.get("environment_selection_sha256") == facts["environment_selection_sha256"]):
                revision = current.get("overlay_revision")
    standalone = profile.get("detect_without_base", False)
    base_source = overlay_activation_command(base)
    overlay_source = overlay_activation_command(base, name)
    setup = ["set -e", *overlay_module_setup(target), *overlay_shell_setup(environment, binding)]
    if not standalone:
        setup.append(base_source)
    detect = command_for(profile["detect"], name, base)
    script = [*setup, "overlay_present=0", f"{detect} || overlay_present=$?",
              'case "$overlay_present" in 0|1) ;; *) exit "$overlay_present";; esac']
    if install:
        if profile.get("activate_creates_overlay"):
            script.append("overlay_present=0")
        else:
            create = command_for(profile["create"], name, base)
            script.extend(['if [ "$overlay_present" -eq 1 ]; then', f"  {create}", f"  {detect}",
                           "  overlay_present=0", "fi"])
    if not allow_base_only:
        script.extend(['if [ "$overlay_present" -eq 1 ]; then', "  echo ONESCIENCE_OVERLAY_MISSING",
                       "  exit 0", "fi"])
    script.extend(['if [ "$overlay_present" -eq 0 ]; then', f"  {overlay_source}"])
    if standalone and allow_base_only:
        script.extend(["else", f"  {base_source}"])
    script.append("fi")
    if packages:
        script.append(command_for(profile["install"], name, base, packages))
    imports = list(dict.fromkeys(imports))
    python_probe = IMPORT_CHECK + OVERLAY_IMPORT_PROBE
    policy = json.dumps([login_libraries, LOGIN_EXEMPT_LIBRARIES if login_node else ()])
    script.append(shlex.join(["python", "-B", "-c", python_probe, policy])
                  + ' "$overlay_present" ' + shlex.join(imports))
    program = "\n".join(script) + "\n"
    if execution["run_site"] == "local":
        result = subprocess.run(["bash", "-l", "-s"], input=program, capture_output=True, text=True, timeout=900)
    else:
        result = run_remote(task_dir, program, 900, "onescience-installer", "overlay")
        if isinstance(result, dict):
            return result
    if result.returncode:
        return {"status": "failed", "reason": "overlay_operation_failed",
                "detail": result.stderr.strip()[-1000:]}
    facts["skill_source"] = {"path": str(Path(__file__).resolve()),
                             "sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    for line in reversed(result.stdout.splitlines()):
        if line == "ONESCIENCE_OVERLAY_MISSING":
            return {"status": "missing", **facts, "overlay_name": name}
        if line.startswith("ONESCIENCE_OVERLAY="):
            observed = json.loads(line.removeprefix("ONESCIENCE_OVERLAY="))
            deferred = observed.pop("deferred_imports", [])
            exempted = observed.pop("exempted_imports", [])
            failures = observed.pop("import_failures", [])
            if failures:
                missing_only = all(item["kind"] == "missing_module" for item in failures)
                reason = "overlay_dependencies_missing" if missing_only else "overlay_import_failed"
                return {"status": "missing" if missing_only else "failed", "reason": reason, **facts,
                        "probe": {**observed, "modules": imports, "import_failures": failures,
                                  "deferred_imports": deferred, "exempted_imports": exempted}, "overlay_name": name,
                        "allow_base_only": allow_base_only}
            if deferred:
                binding["deferred_imports"] = deferred
            if revision is not None:
                binding["revision"] = revision
            return {"status": "success", **facts, "overlay": {**binding, **observed},
                    "probe": {"status": "success", "python": observed["python"], "modules": list(imports),
                              "deferred_imports": deferred, "exempted_imports": exempted}}
    return {"status": "failed", "reason": "overlay_probe_evidence_missing"}


def repair_overlay(site, task_dir, report, package_specs, *, login_libraries=()):
    if report.get("status") != "missing" or report.get("reason") != "overlay_dependencies_missing":
        raise ValueError("Automatic Overlay repair requires a probe reporting missing dependencies")
    probe = report["probe"]
    reported_missing = {item["module"] for item in probe["import_failures"] if item["kind"] == "missing_module"}
    packages = {}
    for entry in package_specs:
        module, _, package = entry.partition("=")
        if module not in reported_missing or module in packages or not package or package.startswith("-"):
            raise ValueError("Each --repair-package must map a distinct reported missing module to a package")
        packages[module] = package
    if not packages:
        raise ValueError("Automatic Overlay repair requires at least one --repair-package MODULE=SPEC")

    imports = probe["modules"]
    fresh = probe_overlay(site, task_dir, imports=imports, login_libraries=login_libraries,
                          allow_base_only=report.get("allow_base_only") is True, required_probe=report)
    if fresh.get("reason") != "overlay_dependencies_missing":
        return fresh
    remaining = {item["module"] for item in fresh["probe"]["import_failures"]}
    selected_packages = list(dict.fromkeys(packages[module] for module in imports
                                           if module in remaining and module in packages))
    if not selected_packages:
        return fresh
    return probe_overlay(site, task_dir, install=True, packages=selected_packages, imports=imports,
                         login_libraries=login_libraries, required_probe=fresh)

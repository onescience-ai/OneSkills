from contextlib import ExitStack
from contextlib import redirect_stderr, redirect_stdout
import importlib.util
from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "task_environment.py"
SPEC = importlib.util.spec_from_file_location("task_environment", SCRIPT)
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


class RemoteInstallerTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.task = Path(directory.name)
        self.config = self.task / ".onescience" / "onescience.json"
        self.config.parent.mkdir()
        self.site = installer.runsite_helpers()

    def save_site(self, **runtime):
        self.config.write_text(json.dumps({"runtime": {
            "execution_profile": {"run_site": "remote", "access_mode": "mcp"},
            "scnet": {"region": "test-region"},
            **runtime,
        }}), encoding="utf-8")

    def test_platform_only_config_hands_off_to_runsite_without_running_a_command(self):
        with patch.object(installer.subprocess, "run") as command:
            for file_exists in (False, True):
                if file_exists:
                    self.save_site()
                result = installer.run_remote(self.task, "python -m pip list", 10, "installer", "verify")
                self.assertEqual(result["blocking_reason"], "installer_ssh_config_missing")
                self.assertEqual(result["purpose"], "installer_ssh")
                self.assertEqual(result["resume_phase"], "verify")
            command.assert_not_called()

    def test_remote_probe_sends_program_only_to_configured_ssh_host(self):
        self.save_site(ssh={"hostname": "login.example", "user": "runner", "port": 2222})
        args = ["installer", "probe-remote", "--task-dir", str(self.task), "--include-current",
                "--setup", "module load science", "--require-env", "/remote path/env",
                "--envs-dir", "/shared envs", "--defer-login-library", "libgalaxyhip.so.5"]
        output = StringIO()
        with patch.object(sys, "argv", args), redirect_stdout(output), \
             patch.object(installer.subprocess, "run",
                          return_value=subprocess.CompletedProcess("ssh", 0, '{"status":"success"}', "")) as ssh:
            self.assertEqual(installer.main(), 0)
        ssh.assert_called_once()
        self.assertEqual(ssh.call_args.args[0][-3:], ["login.example", "bash", "-ls"])
        program = ssh.call_args.kwargs["input"]
        self.assertIn("module load science", program)
        self.assertIn("--require-env '/remote path/env'", program)
        self.assertIn("--envs-dir '/shared envs'", program)
        self.assertIn("--defer-login-library libgalaxyhip.so.5", program)
        self.assertIn("def probe_environment", program)
        self.assertEqual(json.loads(output.getvalue())["status"], "success")

    def test_ssh_failure_preserves_detail_without_fallback(self):
        self.save_site(ssh={"hostname": "login.example", "user": "runner"})
        args = ["installer", "run-remote", "--task-dir", str(self.task), "--resume-phase", "install",
                "--", "python -m pip install example"]
        errors = StringIO()
        with patch.object(sys, "argv", args), redirect_stderr(errors), \
             patch.object(installer.subprocess, "run",
                          return_value=subprocess.CompletedProcess("ssh", 255, "", "Permission denied")) as ssh:
            self.assertEqual(installer.main(), 1)
        ssh.assert_called_once()
        failure = json.loads(errors.getvalue())
        self.assertEqual(failure["blocking_reason"], "installer_ssh_connection_failed")
        self.assertEqual((failure["detail"], failure["resume_phase"]), ("Permission denied", "install"))


class PackageDiscoveryTests(unittest.TestCase):
    def probe(self, *packages, extra_imports=(), login_libraries=()):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for package in packages:
                dist_info = root / f"{package}-1.0.dist-info"
                dist_info.mkdir()
                (dist_info / "METADATA").write_text(f"Name: {package}\nVersion: 1.0\n", encoding="utf-8")
                (root / f"{package}.py").write_text(
                    'raise ImportError("libgalaxyhip.so.5: cannot open shared object file")\n', encoding="utf-8",
                )
            setup = "import sys; sys.path.insert(0, sys.argv.pop(1))\n"
            result = subprocess.run(
                [sys.executable, "-I", "-S", "-c", setup + installer.PROBE, directory,
                 "onescience", "torch", *extra_imports],
                capture_output=True, text=True, check=True,
                env={**os.environ, "ONESCIENCE_PROBE_LOGIN_LIBRARIES": json.dumps(login_libraries)},
            )
            return json.loads(result.stdout.removeprefix(installer.PROBE_MARKER))

    def test_package_records_are_sufficient_even_when_import_would_fail(self):
        result = self.probe("onescience", "torch")
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["installed_packages"], {"onescience": "1.0", "torch": "1.0"})

    def test_each_core_package_is_required(self):
        for package, missing in (("onescience", "torch"), ("torch", "onescience")):
            with self.subTest(missing=missing):
                result = self.probe(package)
                self.assertEqual(result["status"], "missing")
                self.assertEqual(result["missing_package"], missing)

    def test_explicit_extra_dependencies_are_still_imported(self):
        result = self.probe("onescience", "torch", "extra_dependency", extra_imports=("extra_dependency",))
        self.assertEqual(result["status"], "failed")
        self.assertIn("extra_dependency: ImportError", result["error"])

    def test_only_confirmed_compute_node_library_errors_are_deferred(self):
        result = self.probe("onescience", "torch", "affected", extra_imports=("affected",),
                            login_libraries=("libgalaxyhip.so.5",))
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["deferred_imports"], [
            {"module": "affected", "missing_library": "libgalaxyhip.so.5"},
        ])
        result = self.probe("onescience", "torch", "affected", extra_imports=("affected", "missing_module"),
                            login_libraries=("libgalaxyhip.so.5",))
        self.assertEqual(result["status"], "failed")
        self.assertIn("missing_module: ModuleNotFoundError", result["error"])


class OverlayWorkflowTests(unittest.TestCase):
    def test_overlay_login_exemptions_do_not_schedule_runtime_imports(self):
        site = installer.runsite_helpers()
        scripts = SCRIPT.parents[2] / "onescience-runtime" / "scripts"
        with patch.object(sys, "path", [str(SCRIPT.parent), str(scripts), *sys.path]):
            from environment_mode import BASE_ACTIVATORS
            from environment_setup import render_overlay_setup
            from overlay_environment import probe_overlay

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            errors = {
                "msgpack_fixture": "libmsgpackc.so.2",
                "hip_fixture": "libgalaxyhip.so.5",
                "other_fixture": "libgalaxyhip.so.6",
                "denied_fixture": "libmsgpackc.so.2",
            }
            for module, library in errors.items():
                detail = "Permission denied" if module == "denied_fixture" else "No such file or directory"
                (root / f"{module}.py").write_text(
                    f'raise ImportError("{library}: cannot open shared object file: {detail}")\n')
            activate = root / "activate.sh"
            activate.write_text("cd \"$(dirname \"${BASH_SOURCE[0]}\")\"\n")
            receipt = {"execution_target": {"modules": []}, "deployment": "login", "config_sha256": "test",
                       "execution_profile": {"run_site": "local", "execution_mode": "slurm"}}
            runtime = {}
            snapshot = (root / "config.json", None, receipt, {"runtime": runtime})
            account = subprocess.check_output(["id", "-un"], text=True).strip()
            with patch.dict(sys.modules, {"task_environment": installer}), \
                 patch.object(installer, "read_runsite_snapshot", return_value=snapshot), \
                 patch.dict(BASE_ACTIVATORS, {base: str(activate) for base in BASE_ACTIVATORS}):
                for base in ("onescience", "flagos-onescience"):
                    profile = {"base_environment": base, "detect": ["true", "{overlay_name}"],
                               "create": ["true", "{overlay_name}"], "install": ["true", "{overlay_name}", "{packages}"],
                               "login_libraries": ["libmsgpackc.so.2"], "detect_without_base": True}
                    runtime["environment"] = {"mode": "overlay", "base_environment": base, "account": account,
                                              "overlay_name": f"{account}-{base}", "overlay_profile": profile}
                    report = probe_overlay(site, root, imports=("msgpack_fixture", "hip_fixture"))
                    self.assertEqual(report["status"], "success", report)
                    self.assertEqual([item["missing_library"] for item in report["probe"]["exempted_imports"]],
                                     ["libmsgpackc.so.2", "libgalaxyhip.so.5"])
                    runtime["overlay"] = report["overlay"]
                    self.assertNotIn("deferred_imports", runtime["overlay"])
                    self.assertNotIn("import_module", render_overlay_setup(runtime, receipt["execution_target"]))
                failed = probe_overlay(site, root, imports=("denied_fixture", "other_fixture"))
                self.assertEqual(failed["reason"], "overlay_import_failed")
                self.assertEqual(len(failed["probe"]["import_failures"]), 2)
                receipt["deployment"] = "compute"
                self.assertEqual(probe_overlay(site, root, imports=("hip_fixture",))["reason"], "overlay_import_failed")

    def test_sdk_probe_and_install_only_source_the_selected_overlay(self):
        with patch.object(sys, "path", [str(SCRIPT.parent), *sys.path]):
            from overlay_environment import probe_overlay

        runsite = installer.runsite_helpers()
        from environment_mode import local_sdk_overlay_profiles

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("environment_mode.os.access", return_value=True):
                profile = local_sdk_overlay_profiles()["onescience"]
            environment = {"mode": "overlay", "base_environment": "onescience", "account": "runner",
                           "overlay_name": "runner-onescience", "overlay_profile": profile}
            receipt = {"execution_target": {"modules": []},
                       "execution_profile": {"run_site": "local", "execution_mode": "slurm"},
                       "deployment": "login", "config_sha256": "site"}
            snapshot = (root / "onescience.json", None, receipt, {"runtime": {"environment": environment}})
            observed = {"python": sys.executable, "use_overlay": True, "deferred_imports": []}
            result = subprocess.CompletedProcess([], 0, "ONESCIENCE_OVERLAY=" + json.dumps(observed), "")
            with patch.dict(sys.modules, {"task_environment": installer}), \
                 patch.object(installer, "read_runsite_snapshot", return_value=snapshot) as read, \
                 patch("overlay_environment.subprocess.run", return_value=result) as run:
                for install in (False, True):
                    report = probe_overlay(runsite, root, install=install, imports=("torch", "torch"))
                    script = run.call_args.kwargs["input"]
                    lines = [line.strip() for line in script.splitlines()]
                    sources = [line for line in lines if line.startswith("source ")]
                    self.assertEqual(len(sources), 1)
                    self.assertIn("--overlay runner-onescience", sources[0])
                    self.assertLess(script.index(" || overlay_present=$?"), script.index(sources[0]))
                    self.assertEqual(report["probe"]["modules"], ["torch"])
                self.assertEqual(read.call_count, 2)

    def test_both_bases_use_account_overlay_and_the_same_runtime_activation(self):
        runsite = installer.runsite_helpers()
        account = "fixture-runner"
        runtime = SCRIPT.parents[2] / "onescience-runtime" / "scripts" / "environment_setup.py"
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manager = root / "manager.sh"
            manager.write_text(
                'set -e\n'
                'location="$1/$3"\n'
                'case "$2" in\n'
                '  detect) test -d "$location";;\n'
                '  create) mkdir -p "$location";;\n'
                '  install) shift 3; for package; do\n'
                '    echo "$package" >> "$location/install.log"; touch "$location/$package.py";\n'
                '  done;;\n'
                'esac\n'
            )
            launcher = """import runpy, subprocess, sys
from pathlib import Path
shared, script, base, activator, *args = sys.argv[1:]
sys.path[:0] = [shared, str(Path(script).parent)]
from environment_mode import BASE_ACTIVATORS
BASE_ACTIVATORS[base] = activator
run = subprocess.run
def run_with_account(command, *args, **kwargs):
    if command == ["bash", "-l", "-s"]:
        kwargs["input"] = "id() { echo fixture-runner; }\\n" + kwargs["input"]
    return run(command, *args, **kwargs)
subprocess.run = run_with_account
sys.argv = [script, *args]
runpy.run_path(script, run_name="__main__")
"""
            shared = SCRIPT.parents[2] / "onescience-runsite" / "scripts"
            for base in ("onescience", "flagos-onescience"):
                with self.subTest(base=base):
                    task = root / base
                    task.mkdir()
                    activate = task / "activate.sh"
                    activate.write_text(
                        f'export TEST_OVERLAY_BASE="{base}"\n'
                        'if [[ "$1" == "--" ]]; then\n'
                        '  unset PYTHONPATH\n'
                        'elif [[ "$1" == "--overlay" && $# == 2 ]]; then\n'
                        f'  export PYTHONPATH="{root}/$2"\n'
                        'else\n'
                        '  return 2\n'
                        'fi\n'
                    )

                    def cli(script, *args):
                        return [sys.executable, "-B", "-c", launcher, str(shared), str(script),
                                base, str(activate), *args]

                    request = task / "request.json"
                    command = ["bash", str(manager), str(root)]
                    request.write_text(json.dumps({
                        "run_site": "local", "accelerator_kind": "cpu", "user_cpu_request": "local_cpu",
                        "environment_mode": "overlay", "base_environment": base,
                        "overlay_profile": {
                            "base_environment": base,
                            "detect": [*command, "detect", "{overlay_name}"],
                            "create": [*command, "create", "{overlay_name}"],
                            "install": [*command, "install", "{overlay_name}", "{packages}"],
                        },
                    }))
                    args = SimpleNamespace(task_dir=str(task), input=str(request), config_path=None,
                                           verify=False, inspect=False)
                    facts = {"deployment": "unknown", "source": "test", "host": "local",
                             "slurm": False, "cpu_arch": "x86_64", "cpu_count": 2, "memory_gib": 4, "modules": []}
                    with patch.object(runsite, "local_facts", return_value=facts), \
                         patch.object(runsite, "command", return_value=account), redirect_stdout(StringIO()):
                        runsite.cmd_auto(args)
                    cmd = cli(SCRIPT, "overlay", "--task-dir", str(task))
                    missing = json.loads(subprocess.check_output(cmd, text=True))
                    name = f"{account}-{base}"
                    self.assertEqual(missing["status"], "missing")
                    self.assertEqual(missing["overlay_name"], name)
                    base_only = json.loads(subprocess.check_output([*cmd, "--allow-base-only"], text=True))
                    self.assertEqual(base_only["status"], "success", base_only)
                    self.assertIs(base_only["overlay"]["use_overlay"], False)
                    subprocess.check_output([*cmd, "--install"], text=True)
                    overlay_dir = root / name
                    (overlay_dir / "broken_dependency.py").write_text('raise ImportError("ABI mismatch")\n')
                    (overlay_dir / "broken_transitive.py").write_text('import overlay_transitive_test_missing\n')
                    for module, detail in (("broken_dependency", "ABI mismatch"),
                                           ("broken_transitive", "overlay_transitive_test_missing")):
                        broken = json.loads(subprocess.check_output([*cmd, "--import", module], text=True))
                        self.assertEqual(broken["reason"], "overlay_import_failed")
                        self.assertIn(detail, broken["probe"]["import_failures"][0]["detail"])
                    dependencies = task / "dependencies.json"
                    dependencies.write_text(subprocess.check_output(
                        [*cmd, "--import", "overlay_test_dependency"], text=True,
                    ))
                    missing_package = json.loads(dependencies.read_text())
                    self.assertEqual(missing_package["reason"], "overlay_dependencies_missing")
                    self.assertFalse((overlay_dir / "install.log").exists())
                    repair = [*cmd, "--repair-from", str(dependencies),
                              "--repair-package", "overlay_test_dependency=overlay_test_dependency"]
                    saved_receipt = task / ".onescience/runsite_result.json"
                    verified_site = saved_receipt.read_text()
                    saved_receipt.write_text(json.dumps({**json.loads(verified_site), "status": "partial"}))
                    stopped = subprocess.run(repair, text=True, capture_output=True)
                    self.assertNotEqual(stopped.returncode, 0)
                    self.assertFalse((overlay_dir / "install.log").exists())
                    saved_receipt.write_text(verified_site)
                    dependencies.write_text(json.dumps({**missing_package, "runsite_request_sha256": "stale"}))
                    stale_probe = subprocess.run(repair, text=True, capture_output=True)
                    self.assertNotEqual(stale_probe.returncode, 0)
                    self.assertIn("does not match the current Runsite binding", stale_probe.stderr)
                    self.assertFalse((overlay_dir / "install.log").exists())
                    dependencies.write_text(json.dumps(missing_package))
                    subprocess.check_output(repair, text=True)
                    result = subprocess.check_output(repair, text=True)
                    self.assertEqual((overlay_dir / "install.log").read_text(), "overlay_test_dependency\n")
                    probe = task / "probe.json"
                    probe.write_text(result)
                    bind = cli(SCRIPT, "bind", "--task-dir", str(task), "--probe-report", str(probe))
                    binding = json.loads(subprocess.check_output(bind, text=True))["binding"]
                    config = json.loads((task / ".onescience/onescience.json").read_text())["runtime"]
                    self.assertEqual(config["overlay"]["overlay_name"], name)
                    self.assertIs(config["overlay"]["use_overlay"], True)
                    self.assertEqual(config["overlay"]["activation_script"], str(activate))
                    setup = subprocess.check_output(
                        cli(runtime, "--task-dir", str(task)), text=True,
                    )
                    output = subprocess.check_output(
                        ["bash", "-lc", f"id() {{ echo {account}; }}\n" + setup
                         + "\npython -c 'import overlay_test_dependency; import os; "
                         'print(os.environ["TEST_OVERLAY_BASE"])\''], text=True,
                    )
                    self.assertEqual(output.strip(), base)
                    rendered = subprocess.check_output(
                        cli(runtime.with_name("prepare_slurm_job.py"), "--task-dir", str(task),
                            "--input", str(request), "--script", "run_job.sh", "--entry", "train.py"), text=True,
                    )
                    self.assertEqual(json.loads(rendered)["status"], "resolved")
                    script = task / "run_job.sh"
                    subprocess.run(["bash", "-n", script], check=True)
                    self.assertIn(f"source {activate} --overlay {name}", script.read_text())
                    launch = json.loads(script.with_suffix(".sh.launch.json").read_text())
                    self.assertEqual(launch["template"], "overlay/local_direct.sh")
                    self.assertEqual(launch["environment_sha256"], binding["overlay_sha256"])
                    if base == "onescience":
                        update = subprocess.check_output([*cmd, "--install", "--package", "another_dependency"],
                                                         text=True)
                        stale = subprocess.run(bind, text=True, capture_output=True)
                        self.assertNotEqual(stale.returncode, 0)
                        self.assertIn("predates the current installation", stale.stderr)
                        probe.write_text(update)
                        updated = json.loads(subprocess.check_output(bind, text=True))["binding"]
                        self.assertNotEqual(updated["overlay_sha256"], binding["overlay_sha256"])


@unittest.skipUnless(hasattr(os, "geteuid"), "POSIX environment ownership")
class CondaSelectionTests(unittest.TestCase):
    def setUp(self):
        contexts = ExitStack()
        self.addCleanup(contexts.close)
        root = Path(contexts.enter_context(tempfile.TemporaryDirectory())).resolve()
        self.first = root / "home" / "kangdf" / "onescience"
        self.second = root / "scratch" / "onescience"
        self.shared = root / "home" / "other" / "onescience"
        self.shared_second = root / "shared" / "onescience"
        self.alias = root / "alias"
        self.missing = root / "missing"
        self.broken = root / "broken"
        self.owner = os.geteuid()
        for prefix in (self.first, self.second, self.shared, self.shared_second, self.missing, self.broken):
            (prefix / "conda-meta").mkdir(parents=True)
            (prefix / "bin").mkdir()
            (prefix / "bin" / "python").touch()
        self.alias.symlink_to(self.first, target_is_directory=True)
        self.listed = [self.shared, self.second, self.first, self.alias, self.missing]
        self.checked = []
        contexts.enter_context(patch.dict(os.environ, {"CONDA_EXE": "stub-conda", "CONDA_PREFIX": str(self.shared)}))
        contexts.enter_context(patch.object(installer.subprocess, "run", side_effect=self.command))
        stat = Path.stat
        external = {self.shared, self.shared_second}

        def stat_with_owner(path, *args, **kwargs):
            if path in external and "follow_symlinks" not in kwargs:
                return SimpleNamespace(st_uid=self.owner + 1)
            return stat(path, *args, **kwargs)

        contexts.enter_context(patch.object(Path, "stat", stat_with_owner))

    def command(self, command, **kwargs):
        if command == ["stub-conda", "env", "list", "--json"]:
            return subprocess.CompletedProcess(command, 0, json.dumps({"envs": list(map(str, self.listed))}), "")
        if command[0] == sys.executable:
            evidence = {"status": "success", "python": sys.executable, "prefix": sys.prefix}
            return subprocess.CompletedProcess(command, 0, installer.PROBE_MARKER + json.dumps(evidence), "")
        self.assertEqual(command[:3], ["stub-conda", "run", "--prefix"])
        prefix = Path(command[3])
        self.checked.append(prefix)
        if prefix == self.broken:
            raise subprocess.TimeoutExpired(command, kwargs["timeout"])
        evidence = {
            "prefix": str(prefix),
            "python": str(prefix / "bin" / "python"),
            "modules": command[9:],
            "status": "missing" if prefix == self.missing else "success",
        }
        return subprocess.CompletedProcess(command, 0, installer.PROBE_MARKER + json.dumps(evidence), "")

    def probe(self, **kwargs):
        return installer.probe_environment("site-digest", str(self.shared), ["torch"], **kwargs)

    def test_popup_lists_only_two_owned_environments_even_if_shared_is_active_and_preferred(self):
        result = self.probe()
        self.assertEqual(result["status"], "needs_selection")
        self.assertEqual(result["next_action"], "choose_conda_environment")
        self.assertEqual(result["candidates"], [
            {"env_name": "onescience", "env_prefix": str(self.first)},
            {"env_name": "onescience", "env_prefix": str(self.second)},
        ])
        self.assertCountEqual(self.checked, [self.first, self.second, self.shared, self.missing])
        self.assertNotIn("conda", result)

    def test_sole_owned_environment_wins(self):
        self.listed.remove(self.second)
        result = self.probe()
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["conda"]["env_prefix"], str(self.first))
        self.assertEqual(result["conda"]["env_name"], self.first.name)
        self.assertEqual(result["probe"]["modules"], ["onescience", "torch"])

    def test_sole_shared_environment_is_reused(self):
        self.listed = [self.shared, self.missing]
        result = self.probe()
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["conda"]["env_prefix"], str(self.shared))

    def test_multiple_shared_environments_use_the_same_selection_popup(self):
        self.listed = [self.shared, self.shared_second]
        result = self.probe()
        self.assertEqual(result["status"], "needs_selection")
        self.assertEqual(result["next_action"], "choose_conda_environment")
        self.assertCountEqual([item["env_prefix"] for item in result["candidates"]],
                              [str(self.shared), str(self.shared_second)])
        self.assertNotIn("conda", result)

    def test_unlisted_active_environment_and_configured_shared_directory_are_checked(self):
        self.listed = [self.missing]
        result = installer.probe_environment(
            "site-digest", None, [], envs_dirs=[str(self.shared_second.parent)],
        )
        self.assertEqual(result["status"], "needs_selection")
        self.assertCountEqual(self.checked, [self.shared, self.shared_second, self.missing])

    def test_current_python_is_used_only_after_checking_conda(self):
        with patch.object(sys, "prefix", str(self.missing.parent)):
            result = self.probe(include_current=True)
            self.assertEqual(result["status"], "needs_selection")
            self.assertCountEqual(self.checked, [self.first, self.second, self.shared, self.missing])
            self.listed = [self.missing]
            with patch.dict(os.environ, {"CONDA_PREFIX": ""}):
                result = installer.probe_environment("site-digest", None, [], include_current=True)
            self.assertEqual(result["conda"], {"enabled": False, "python_executable": sys.executable})

    def test_rechecks_only_the_selected_absolute_prefix(self):
        result = self.probe(required=str(self.second))
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["conda"]["env_prefix"], str(self.second))
        self.assertEqual(self.checked, [self.second])
        self.assertIn(str(self.second), result["conda"]["activate_script"])

    def test_fixed_name_cannot_fall_back_to_an_unrelated_environment(self):
        self.assertEqual(self.probe(required="not-installed")["status"], "missing")
        self.assertEqual(self.checked, [])

    def test_no_compatible_environment_and_probe_failure_have_distinct_results(self):
        self.listed = [self.missing]
        with patch.dict(os.environ, {"CONDA_PREFIX": ""}):
            result = installer.probe_environment("site-digest", None, ["torch"])
            self.assertEqual(result["status"], "missing")
            self.listed.append(self.broken)
            result = installer.probe_environment("site-digest", None, ["torch"])
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["failures"][0]["prefix"], str(self.broken))


if __name__ == "__main__":
    unittest.main()

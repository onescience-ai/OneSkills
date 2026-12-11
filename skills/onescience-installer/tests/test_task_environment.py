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

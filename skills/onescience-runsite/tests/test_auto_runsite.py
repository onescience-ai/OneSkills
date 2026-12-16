import json
import os
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import auto_runsite
import environment_mode
import runsite_config


class LocalHardwareTests(unittest.TestCase):
    def test_slurm_query_records_why_output_is_unavailable(self):
        probes = [
            (FileNotFoundError(), {"status": "command_missing"}),
            (subprocess.TimeoutExpired("sinfo", 8), {"status": "timeout", "timeout_seconds": 8}),
            (subprocess.CompletedProcess([], 1, "", "controller unavailable\n"),
             {"status": "failed", "exit_code": 1, "detail": "controller unavailable"}),
            (subprocess.CompletedProcess([], 0, "", ""), {"status": "empty"}),
        ]
        for response, expected in probes:
            with self.subTest(expected=expected), patch.dict(os.environ, {}, clear=True), \
                 patch.object(auto_runsite.shutil, "which", return_value="/usr/bin/sbatch"), \
                 patch.object(auto_runsite, "local_sdk_overlay_profiles", return_value={}), \
                 patch.object(auto_runsite.subprocess, "run", side_effect=[
                     subprocess.CompletedProcess([], 0, "", ""), response,
                 ]):
                facts = auto_runsite.local_facts(slurm_only=True)
            self.assertEqual(facts["local_slurm_queries"]["sinfo"], expected)
            self.assertFalse(facts["slurm"])

    def test_dcu_memory_accepts_mib_and_byte_fields(self):
        for label, total, used in (("MiB", "65520", "16368"), ("B", 65520 * 1024**2, 16368 * 1024**2)):
            with self.subTest(unit=label), patch.dict(os.environ, {"ROCR_VISIBLE_DEVICES": "1"}, clear=True), \
                 patch.object(auto_runsite, "command", return_value=json.dumps({"card1": {
                     f"vram Total Memory ({label})": total, f"vram Total Used Memory ({label})": used,
                 }})):
                self.assertEqual(auto_runsite.device_memory("dcu"), [48.0])

    def test_dcu_memory_falls_back_to_hy_smi_and_applies_allocation_mask(self):
        usage = {"card1": {"vram Total Memory (MiB)": "65520", "vram Total Used Memory (MiB)": "16368"}}
        with patch.dict(os.environ, {"SLURM_JOB_ID": "42", "SLURM_JOB_GPUS": "1"}, clear=True), \
             patch.object(auto_runsite, "command", side_effect=["unsupported query", json.dumps(usage)]) as tools:
            self.assertEqual(auto_runsite.device_memory("dcu"), [48.0])
        self.assertEqual([call.args[0] for call in tools.call_args_list], ["rocm-smi", "hy-smi"])

    def test_visible_dcu_with_unknown_free_memory_keeps_dcu_priority(self):
        usage = {"card0": {"vram Total Memory (MiB)": "65520"}}
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(auto_runsite, "command", return_value=json.dumps(usage)) as tools:
            self.assertEqual(auto_runsite.device_memory("dcu"), [0])
        tools.assert_called_once_with("rocm-smi", "--showmeminfo", "vram", "--json")

    def test_sysfs_counts_unique_hycu_pci_devices(self):
        with tempfile.TemporaryDirectory() as directory:
            drm = Path(directory)
            for index, driver, pci_slot in (
                (128, "hycu", "0000:09:00.0"),
                (129, "hycu", "0000:09:00.0"),
                (130, "hycu", "0000:36:00.0"),
                (131, "amdgpu", "0000:55:00.0"),
            ):
                device = drm / f"renderD{index}" / "device"
                device.mkdir(parents=True)
                (device / "uevent").write_text(f"DRIVER={driver}\nPCI_SLOT_NAME={pci_slot}\n")
            self.assertEqual(runsite_config.count_sysfs_dcus(drm), 2)

    def test_hardware_probe_falls_back_after_tools_fail(self):
        responses = [
            subprocess.TimeoutExpired("rocm-smi", 5),
            subprocess.CompletedProcess("hy-smi", 1, stdout="No devices"),
            subprocess.CompletedProcess("nvidia-smi", 0, stdout='Field "name" is not a valid field to query.\n'),
        ]
        with patch.object(runsite_config.shutil, "which", side_effect=lambda command: command), \
             patch.object(runsite_config.subprocess, "run", side_effect=responses) as tools, \
             patch.object(runsite_config, "count_sysfs_dcus", return_value=8):
            result = runsite_config.detect_hardware()
        self.assertEqual([call.args[0][0] for call in tools.call_args_list], ["rocm-smi", "hy-smi", "nvidia-smi"])
        self.assertTrue(result["hardware_detected"])
        self.assertEqual(result["accelerator_kind"], "dcu")
        self.assertEqual(result["detection_source"], "sysfs")
        self.assertEqual(result["physical_device_count"], 8)

    def test_successful_smi_probe_skips_remaining_methods(self):
        response = subprocess.CompletedProcess("nvidia-smi", 0, stdout="GPU-01234567-1234-1234-1234-123456789abc\n")
        with patch.object(runsite_config.shutil, "which", side_effect=lambda name: name if name == "nvidia-smi" else None), \
             patch.object(runsite_config.subprocess, "run", return_value=response) as tools, \
             patch.object(runsite_config, "count_sysfs_dcus") as sysfs:
            result = runsite_config.detect_hardware()
        tools.assert_called_once()
        sysfs.assert_not_called()
        self.assertEqual(result["detection_source"], "nvidia-smi")

    def test_hy_smi_device_row_is_positive_evidence(self):
        responses = [
            subprocess.CompletedProcess("rocm-smi", 0, stdout="No devices\n"),
            subprocess.CompletedProcess("hy-smi", 0, stdout="HCU   Temp    VRAM%\n0   57.0C   9%\n"),
        ]
        with patch.object(runsite_config.shutil, "which", side_effect=lambda command: command), \
             patch.object(runsite_config.subprocess, "run", side_effect=responses) as tools:
            result = runsite_config.detect_hardware()
        self.assertEqual(result["accelerator_kind"], "dcu")
        self.assertEqual(result["detection_source"], "hy-smi")
        self.assertEqual([call.args[0][0] for call in tools.call_args_list], ["rocm-smi", "hy-smi"])

    def test_ssh_probe_short_circuits_after_valid_dcu_result(self):
        mock_devices = r'''
rocm-smi() { printf '%s\n' 'DCU[0] : Card Model: K100'; }
hy-smi() { printf '%s\n' 'hy-smi was unexpectedly called' >&3; return 1; }
nvidia-smi() { printf '%s\n' 'nvidia-smi was unexpectedly called' >&3; return 1; }
exec 3>&2
'''
        command = runsite_config.remote_hardware_probe({"dcu": "DCU:detected", "gpu": "GPU:detected"})
        result = subprocess.run(["bash", "-c", mock_devices + "\n" + command + "\n echo scheduler"],
                                capture_output=True, text=True, check=True)
        self.assertEqual(result.stdout.splitlines(), ["DCU:detected", "scheduler"])
        self.assertEqual(result.stderr, "")


class AutoRunsiteTests(unittest.TestCase):
    def overlay_profile(self, base):
        return {"base_environment": base,
                "detect": ["manager", "detect", "{overlay_name}"],
                "create": ["manager", "create", "{overlay_name}"],
                "install": ["manager", "install", "{overlay_name}", "{packages}"]}

    def test_fixed_base_scripts_use_the_overlay_option(self):
        from environment_mode import overlay_activation_command

        root = "/work2/share/sghpc_sdk/Linux_x86_64/26.10/AIFramework/miniconda3/envs"
        self.assertEqual(overlay_activation_command("onescience", "user-onescience"),
                         f"source {root}/only-onescience/activate-current.sh --overlay user-onescience || exit 1")
        self.assertEqual(overlay_activation_command("flagos-onescience", "user-flagos-onescience"),
                         f"source {root}/flgos-onescience/activate.sh --overlay user-flagos-onescience || exit 1")
        self.assertEqual(overlay_activation_command("onescience"),
                         f"source {root}/only-onescience/activate-current.sh -- || exit 1")

    def test_sdk_overlay_detects_current_release_only(self):
        script = self.task / "release-1" / "activate.sh"
        script.parent.mkdir()
        script.touch()
        current = self.task / "activate-current.sh"
        current.symlink_to(script)
        with patch.dict(environment_mode.BASE_ACTIVATORS, {"onescience": str(current)}):
            profile = environment_mode.local_sdk_overlay_profiles()["onescience"]
        argv = [word.replace("{overlay_name}", "user-onescience") for word in profile["detect"]]
        root = self.task / "venvs"
        env = dict(os.environ, ONESCIENCE_OVERLAY_ROOT=str(root))
        (root / "user-onescience").mkdir(parents=True)
        self.assertEqual(subprocess.run(argv, env=env).returncode, 1)
        (root / "release-1" / "user-onescience").mkdir(parents=True)
        self.assertEqual(subprocess.run(argv, env=env).returncode, 0)

    @patch.object(auto_runsite, "command", return_value="runner")
    def test_local_sdk_overlay_binds_user_directories(self, _command):
        directories = {
            "ONESCIENCE_USER_VENV_ROOT": str(self.task / "venvs"),
            "ONESCIENCE_USER_CACHE_ROOT": str(self.task / "cache"),
        }
        with patch.dict(os.environ, directories), patch.object(environment_mode.os, "access", return_value=True):
            profiles = environment_mode.local_sdk_overlay_profiles()
        request = {**self.spec, "environment_mode": "overlay", "base_environment": "onescience"}
        facts = {**self.local, "overlay_profiles": profiles}
        result = auto_runsite.select_site(self.task, self.config, request, facts, {})
        self.assertEqual(result["status"], "success")
        selected = json.loads(self.config.read_text())["runtime"]["environment"]
        self.assertEqual(selected["overlay_profile"]["sdk_dirs"], directories)

    def test_overlay_without_base_returns_both_choices_before_binding(self):
        profiles = {base: self.overlay_profile(base) for base in ("onescience", "flagos-onescience")}
        for preferred in (None, "retired-base"):
            with self.subTest(preferred=preferred):
                request = {**self.spec, "environment_mode": "overlay", "environment_profiles": {
                    "overlay": profiles, "default_base_environment": preferred,
                }}
                result = auto_runsite.select_site(self.task, self.config, request, self.local, {})
                self.assertEqual(result["status"], "partial")
                self.assertEqual(result["next_action"], "choose_base_environment")
                self.assertEqual([item["base_environment"] for item in result["candidates"]],
                                 ["onescience", "flagos-onescience"])
                self.assertFalse(self.config.exists())

    @patch.object(auto_runsite, "command", return_value="runner")
    def test_default_overlay_binds_the_only_base_and_reuses_it_on_resume(self, _command):
        base = "onescience"
        request = {"resource_requirements": self.spec["resource_requirements"],
                   "environment_profiles": {"overlay": {base: self.overlay_profile(base)}}}
        initial = auto_runsite.select_site(self.task, self.config, request, self.local, {})
        self.assertEqual(initial["execution_target"]["base_environment"], base)
        request["environment_profiles"]["overlay"]["flagos-onescience"] = self.overlay_profile("flagos-onescience")
        resumed = auto_runsite.select_site(self.task, self.config, {**request, "resume_environment": True},
                                           self.local, {}, initial)
        self.assertEqual(resumed["status"], "success")
        self.assertEqual(resumed["environment_selection_sha256"], initial["environment_selection_sha256"])

    @patch.object(auto_runsite, "command", return_value="runner")
    def test_new_execution_defaults_to_overlay_and_same_site_can_switch_modes(self, _command):
        profiles = {base: self.overlay_profile(base) for base in ("onescience", "flagos-onescience")}
        request = {**self.spec, "environment_profiles": {
            "overlay": profiles, "direct": True, "default_base_environment": "flagos-onescience",
        }}
        request.pop("environment_mode")
        overlay = auto_runsite.select_site(self.task, self.config, request, self.local, {})
        self.assertEqual(overlay["execution_target"]["base_environment"], "flagos-onescience")
        direct = auto_runsite.select_site(self.task, self.config, self.spec, self.local, {})
        self.assertEqual(overlay["config_sha256"], direct["config_sha256"])
        self.assertNotEqual(overlay["environment_selection_sha256"], direct["environment_selection_sha256"])
        with self.assertRaisesRegex(ValueError, "selected environment"):
            auto_runsite.verify_handoff(overlay, self.task, self.config)
        auto_runsite.verify_handoff(direct, self.task, self.config)
        overlay = auto_runsite.select_site(self.task, self.config, request, self.local, {})
        self.assertEqual(overlay["execution_target"]["environment_mode"], "overlay")

    def test_missing_overlay_requests_profiles_even_when_direct_is_supported(self):
        request = {"project_name": self.spec["project_name"], "resource_requirements": self.spec["resource_requirements"]}
        result = auto_runsite.select_site(self.task, self.config, request, self.local, {})
        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["next_action"], "resolve_environment_profiles")
        self.assertEqual(result["reason"], "overlay_profile_missing")
        self.assertEqual(result["candidates"], [])
        self.assertFalse(self.config.exists())

    def test_missing_selected_base_offers_only_available_overlay_base(self):
        request = {**self.spec, "environment_mode": "overlay", "base_environment": "flagos-onescience",
                   "environment_profiles": {"overlay": {"onescience": self.overlay_profile("onescience")}}}
        result = auto_runsite.select_site(self.task, self.config, request, self.local, {})
        self.assertEqual(result["next_action"], "choose_base_environment")
        self.assertEqual([item["base_environment"] for item in result["candidates"]], ["onescience"])
        self.assertTrue(all(item["environment_mode"] == "overlay" for item in result["candidates"]))
        self.assertFalse(self.config.exists())

    def setUp(self):
        working_dir = tempfile.TemporaryDirectory()
        self.addCleanup(working_dir.cleanup)
        self.task = Path(working_dir.name) / "run01"
        self.task.mkdir()
        self.config = self.task / ".onescience" / "onescience.json"
        self.spec = {
            "project_name": "model-project",
            "environment_mode": "direct",
            "resource_requirements": {
                "device_memory_gib": 20,
                "slurm": {"nodes": 1, "gpus_per_node": 2, "cpus_per_task": 8,
                          "ntasks_per_node": 1, "memory": "24G", "time_limit": "02:00:00"},
            },
        }
        self.partition = {"partition": "gpu", "gpu_type": "gpu", "nodes": 8, "gpus_per_node": 4}
        self.local = {"deployment": "compute", "source": "fixture", "host": "compute001", "slurm": True,
                      "cpu_arch": "x86_64", "partitions": [self.partition],
                      "devices": {"gpu": [22, 24]}, "cpu_count": 8, "memory_gib": 32}

    def choose(self, facts, seed=None):
        return auto_runsite.select_site(self.task, self.config, {"environment_mode": "direct", **self.spec},
                                        facts, seed or {})

    def test_compute_node_runs_direct_with_sufficient_resources(self):
        result = self.choose(self.local, {"runtime": {"script": {"code_path": "train.py"},
                                                       "conda": {"env_name": "science"}}})
        runtime = json.loads(self.config.read_text())["runtime"]
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["config_path"], str(self.config))
        self.assertIsNone(runtime["execution_profile"]["execution_mode"])
        self.assertEqual(runtime["script"], {"code_path": "train.py", "work_dir": str(self.task)})
        self.assertEqual(runtime["conda"]["env_name"], "science")
        self.assertEqual(result["execution_target"]["work_dir"], str(self.task))
        self.assertTrue({"modules", "resources", "env_vars"}.isdisjoint(runtime))

    def test_explicit_local_cpu_writes_config_and_receipt_without_slurm(self):
        request = self.task / "request.json"
        request.write_text(json.dumps({"run_site": "local", "accelerator_kind": "cpu", "environment_mode": "direct",
                                       "user_cpu_request": "local_cpu"}))
        args = SimpleNamespace(task_dir=str(self.task), config_path=None, input=str(request),
                               verify=False, inspect=False)
        facts = {**self.local, "deployment": "unknown", "slurm": False, "devices": {}}
        with patch.object(auto_runsite, "local_facts", return_value=facts), redirect_stdout(StringIO()):
            auto_runsite.cmd_auto(args)
            args.verify = True
            auto_runsite.cmd_auto(args)
        runtime = json.loads(self.config.read_text())["runtime"]
        receipt = json.loads(self.config.with_name("runsite_result.json").read_text())
        self.assertEqual(receipt["execution_target"]["accelerator_kind"], "cpu")
        self.assertEqual(runtime["execution_profile"], {
            "run_site": "local", "execution_mode": None, "access_mode": "",
        })
        self.assertIsNone(runtime["cluster"])

    def test_local_cpu_requires_resources_to_fit(self):
        self.spec = {"run_site": "local", "accelerator_kind": "cpu", "user_cpu_request": "local_cpu",
                     "resource_requirements": {"slurm": {"cpus_per_task": 16}}}
        result = self.choose(self.local)
        self.assertEqual(result["reason"], "insufficient_local_cpu_resources")
        self.assertFalse(self.config.exists())

    def test_unmarked_cpu_parameters_do_not_disable_accelerator_selection(self):
        self.spec.update(run_site="local", accelerator_kind="cpu", job_resources={"gpu_type": "cpu"})
        self.spec["resource_requirements"]["slurm"]["gpu_type"] = "cpu"
        request = self.task / "request.json"
        request.write_text(json.dumps(self.spec))
        args = SimpleNamespace(task_dir=str(self.task), config_path=None, input=str(request),
                               verify=False, inspect=False)
        with patch.object(auto_runsite, "local_facts", return_value=self.local) as probe, redirect_stdout(StringIO()):
            auto_runsite.cmd_auto(args)
            probe.assert_called_once_with(None)
            args.verify = True
            auto_runsite.cmd_auto(args)
        saved = json.loads(self.config.with_name("runsite_request.json").read_text())
        self.assertNotIn("accelerator_kind", saved)
        self.assertNotIn("gpu_type", saved["job_resources"])
        self.assertNotIn("gpu_type", saved["resource_requirements"]["slurm"])
        self.assertEqual(saved["resource_requirements"]["slurm"]["cpus_per_task"], 8)
        self.assertEqual(self.choose(self.local)["execution_target"]["accelerator_kind"], "gpu")

    def test_explicit_cpu_device_without_local_direct_uses_cpu_slurm(self):
        self.spec = {"accelerator_kind": "cpu", "user_cpu_request": "cpu"}
        partitions = auto_runsite.parse_partitions("cpu*|(null)|up|8\ngpu|gpu:a100:4|up|8")
        facts = {**self.local, "partitions": partitions}
        selected = self.choose(facts)
        self.assertEqual(selected["execution_profile"]["execution_mode"], "slurm")
        self.assertEqual(selected["execution_target"]["partition"], "cpu")
        config = json.loads(self.config.read_text())
        self.assertEqual(config["runtime"]["cluster"][0]["gpus_per_node"], 0)
        self.spec = {"execution_mode": "slurm"}
        self.assertEqual(self.choose(facts)["execution_target"]["partition"], "gpu")

    def test_unspecified_device_uses_local_accelerator_partition_without_visible_devices(self):
        self.spec["resource_requirements"]["cpu_fallback_supported"] = True
        self.spec["policy"] = {"allow_remote": False}
        facts = {**self.local, "deployment": "login", "devices": {}}
        selected = self.choose(facts)
        self.assertEqual(selected["execution_profile"]["execution_mode"], "slurm")
        self.assertEqual(selected["execution_target"]["accelerator_kind"], "gpu")
        self.assertEqual(selected["unsupported_request_fields"], [
            "resource_requirements.cpu_fallback_supported", "policy.allow_remote",
        ])

    def test_partial_remote_discovery_keeps_local_slurm_timeout(self):
        query = {"sinfo": {"status": "timeout", "timeout_seconds": 8}}
        facts = {**self.local, "deployment": "unknown", "slurm": False, "devices": {},
                 "local_slurm_queries": query}
        result = self.choose(facts)
        self.assertEqual((result["status"], result["next_action"], result["access_mode"]),
                         ("partial", "probe_remote", "mcp"))
        self.assertEqual(result["local_slurm_queries"], query)
        self.assertEqual(result["local_selection_reason"], "no_local_slurm_or_sufficient_compute_allocation")
        self.assertFalse(self.config.exists())

    def test_cli_writes_and_recovers_a_verified_handoff(self):
        request = self.task / "request.json"
        request.write_text(json.dumps(self.spec))
        args = SimpleNamespace(task_dir=str(self.task), config_path=None, input=str(request), verify=False, inspect=True)
        with patch.object(auto_runsite, "local_facts", return_value=self.local), redirect_stdout(StringIO()):
            auto_runsite.cmd_auto(args)
            self.assertFalse(self.config.exists())
            args.inspect = False
            auto_runsite.cmd_auto(args)
            receipt = self.config.with_name("runsite_result.json")
            self.assertTrue(receipt.is_file())
            receipt.unlink()
            auto_runsite.cmd_auto(args)
            args.verify = True
            auto_runsite.cmd_auto(args)
            runtime = json.loads(self.config.read_text())
            runtime["runtime"]["conda"] = {"env_name": "science"}
            self.config.write_text(json.dumps(runtime))
            auto_runsite.cmd_auto(args)
            runtime["runtime"]["script"]["work_dir"] = "/other"
            self.config.write_text(json.dumps(runtime))
            with self.assertRaisesRegex(ValueError, "does not match"):
                auto_runsite.cmd_auto(args)

    def test_identical_slurm_request_reuses_handoff_until_site_refresh(self):
        request = self.task / "request.json"
        request.write_text(json.dumps({**self.spec, "execution_mode": "slurm"}))
        args = SimpleNamespace(task_dir=str(self.task), config_path=None, input=str(request),
                               verify=False, inspect=False, refresh_site=False)
        with patch.object(auto_runsite.socket, "gethostname", return_value=self.local["host"]), \
             patch.object(auto_runsite, "local_facts", return_value=self.local) as probe, redirect_stdout(StringIO()):
            auto_runsite.cmd_auto(args)
            self.assertEqual(json.loads(self.config.read_text())["runtime"]["execution_profile"]["execution_mode"], "slurm")
            auto_runsite.cmd_auto(args)
            probe.assert_called_once_with(None, slurm_only=True)
            args.refresh_site = True
            auto_runsite.cmd_auto(args)
            self.assertEqual(probe.call_count, 2)

    def test_legacy_fields_move_out_of_the_configuration(self):
        self.config.parent.mkdir()
        self.config.write_text(json.dumps({"runtime": {
            "modules": ["site/module"],
            "env_vars": {"ONESCIENCE_DATASETS_DIR": "/site/data", "SITE_VALUE": "value"},
            "resources": {"gpu_type": "gpu"},
            "conda": {"env_name": "science"},
        }}))
        result = self.choose(self.local)
        runtime = json.loads(self.config.read_text())["runtime"]
        self.assertTrue({"modules", "resources", "env_vars"}.isdisjoint(runtime))
        self.assertEqual(runtime["conda"], {"env_name": "science"})
        self.assertEqual(result["execution_target"]["modules"], ["site/module"])
        self.assertEqual(result["execution_target"]["env_vars"]["SITE_VALUE"], "value")
        self.assertEqual(result["shared_roots"]["roots"]["ONESCIENCE_DATASETS_DIR"]["path"], "/site/data")

    def test_compute_node_uses_slurm_when_one_card_lacks_memory(self):
        result = self.choose({**self.local, "devices": {"gpu": [32, 16]}})
        self.assertEqual(result["execution_profile"]["execution_mode"], "slurm")

    def test_physical_dcu_inventory_does_not_qualify_for_direct_execution(self):
        hardware = {"accelerator_kind": "dcu", "detection_source": "sysfs", "physical_device_count": 8}
        partition = {**self.partition, "partition": "dcu", "gpu_type": "dcu"}
        result = self.choose({**self.local, "devices": {"dcu": []}, "partitions": [partition],
                              "local_hardware": hardware})
        self.assertEqual(result["execution_profile"]["execution_mode"], "slurm")
        self.assertEqual(result["local_hardware"], hardware)

    def test_compute_node_uses_multinode_slurm_for_multinode_request(self):
        self.spec["resource_requirements"]["slurm"]["nodes"] = 2
        result = self.choose(self.local)
        self.assertEqual(result["execution_profile"]["execution_mode"], "slurm")
        self.assertEqual(json.loads(self.config.read_text())["runtime"]["cluster"][0]["nodes"], 2)

    def test_login_runs_direct_with_sufficient_resources(self):
        result = self.choose({**self.local, "deployment": "login"})
        self.assertIsNone(result["execution_profile"]["execution_mode"])
        self.assertEqual(result["site_facts"]["scope"], "target_process")

    def test_workstation_runs_direct_with_sufficient_resources(self):
        result = self.choose({**self.local, "deployment": "unknown", "slurm": False, "partitions": [],
                              "devices": {"gpu": [12, 22, 24]}})
        self.assertIsNone(result["execution_profile"]["execution_mode"])

    def test_selected_dcu_capacity_shortage_uses_slurm(self):
        result = self.choose({**self.local, "devices": {"dcu": [12, 24], "gpu": [22, 24]}})
        self.assertEqual(result["execution_profile"]["execution_mode"], "slurm")

    def test_inference_can_reselect_slurm_after_local_preflight(self):
        initial = self.choose({**self.local, "deployment": "login"})
        self.assertIsNone(initial["execution_profile"]["execution_mode"])
        self.spec["execution_mode"] = "slurm"
        result = self.choose({**self.local, "deployment": "login"})
        self.assertEqual(result["execution_profile"], {"run_site": "local", "access_mode": "", "execution_mode": "slurm"})
        self.assertEqual(result["execution_target"]["work_dir"], str(self.task))
        self.assertEqual(json.loads(self.config.read_text())["runtime"]["cluster"][0]["gpus_per_node"], 2)

    def test_missing_job_fields_use_slurm_defaults(self):
        self.spec["resource_requirements"]["slurm"] = {"gpus_per_node": 2}
        result = self.choose({**self.local, "deployment": "login"})
        self.assertEqual(result["status"], "success")
        cluster, = json.loads(self.config.read_text())["runtime"]["cluster"]
        self.assertEqual(cluster["gpus_per_node"], 2)
        self.assertEqual(cluster["cpus_per_task"], 8)

    def test_slurm_writes_all_compatible_queues_and_site_memory_rules(self):
        self.spec = {"execution_mode": "slurm", "accelerator_kind": "dcu"}
        partitions = auto_runsite.slurm_partitions(
            "primary*|dcu:Hygon:8|up|8\nbusy|dcu:Hygon:8|up|2\nprivate|dcu:Hygon:8|up|2",
            "PartitionName=primary DefMemPerCPU=3888\n"
            "PartitionName=busy MaxMemPerCPU=2048\n"
            "PartitionName=private AllowAccounts=another-account",
            "primary 3888 128",
            "test-account|",
        )
        self.assertEqual(self.choose({**self.local, "partitions": partitions})["status"], "success")
        candidates = json.loads(self.config.read_text())["runtime"]["cluster"]
        self.assertEqual([row["partition"] for row in candidates], ["primary", "busy"])
        self.assertEqual([row["memory"] for row in candidates], ["31104M", "16384M"])
        self.assertEqual(candidates[0]["slurm_limits"]["max_mem_per_cpu_mib"], 3888)

    def test_shared_roots_use_explicit_then_environment_then_site_default(self):
        defaults = {"ONESCIENCE_DATASETS_DIR": str(self.task), "ONESCIENCE_MODELS_DIR": str(self.task)}
        with patch.dict(os.environ, {"ONESCIENCE_DATASETS_DIR": "/env-data"}, clear=True), \
             patch.object(auto_runsite, "load_asset_json", return_value=defaults):
            roots = auto_runsite.resolve_shared_roots(
                {"env_vars": {"ONESCIENCE_DATASETS_DIR": "/site-data"}},
                {"kind": "local", "host": "compute001"},
            )["roots"]
        self.assertEqual(roots["ONESCIENCE_DATASETS_DIR"], {"path": "/site-data", "source": "site_config"})
        self.assertEqual(roots["ONESCIENCE_MODELS_DIR"], {"path": str(self.task), "source": "site_default"})

    def test_remote_target_does_not_inherit_local_roots(self):
        identity = {"kind": "scnet", "region": "test", "cluster": "target"}
        with patch.dict(os.environ, {"ONESCIENCE_DATASETS_DIR": "/controller-data"}, clear=True):
            roots = auto_runsite.resolve_shared_roots(
                {"execution_profile": {"run_site": "local"}, "env_vars": {"ONESCIENCE_DATASETS_DIR": "/prior"}},
                identity, {"target_env": {"ONESCIENCE_MODELS_DIR": "/target-models"}},
            )["roots"]
        self.assertEqual(roots["ONESCIENCE_DATASETS_DIR"]["source"], "unset")
        self.assertEqual(roots["ONESCIENCE_MODELS_DIR"], {"path": "/target-models", "source": "target_environment"})

    def test_salloc_does_not_turn_a_login_host_into_a_compute_host(self):
        with patch.dict(os.environ, {"SLURM_JOB_ID": "101", "SLURM_JOB_NODELIST": "n[1-2]"}, clear=True), \
             patch.object(auto_runsite.platform, "system", return_value="Linux"), \
             patch.object(auto_runsite.socket, "gethostname", return_value="login2"), \
             patch.object(auto_runsite.shutil, "which", return_value="/usr/bin/sbatch"), \
             patch.object(auto_runsite, "command_result", side_effect=[
                 ("n1\nn2", {"status": "success"}), ("", {"status": "empty"}),
                 ("gpu*|gpu:a100:4|up|8", {"status": "success"}), ("", {"status": "empty"}),
             ]), \
             patch.object(auto_runsite, "device_memory", return_value=[32]) as probe:
            self.assertEqual(auto_runsite.local_facts()["deployment"], "login")
            probe.assert_called_once_with("dcu", use_allocation=False)

    def test_workstation_device_queries_use_dcu_first_and_respect_explicit_gpu(self):
        with patch.dict(os.environ, {}, clear=True), \
             patch.object(auto_runsite.platform, "system", return_value="Linux"), \
             patch.object(auto_runsite.shutil, "which", return_value=None), \
             patch.object(auto_runsite, "command", return_value=""), \
             patch.object(auto_runsite, "device_memory", return_value=[0]) as probe:
            self.assertEqual(auto_runsite.local_facts()["devices"], {"dcu": [0]})
            probe.assert_called_once_with("dcu", use_allocation=False)
            probe.reset_mock()
            self.assertEqual(auto_runsite.local_facts("gpu")["devices"], {"gpu": [0]})
            probe.assert_called_once_with("gpu", use_allocation=False)
            probe.reset_mock()
            probe.side_effect = [[], [24]]
            self.assertEqual(auto_runsite.local_facts()["devices"], {"gpu": [24]})
            self.assertEqual([call.args[0] for call in probe.call_args_list], ["dcu", "gpu"])

    def test_windows_uses_mcp_then_scnet_then_ssh_and_paths_are_stable(self):
        platform_target = {"kind": "scnet", "region": "region1", "cluster": "cluster1"}
        self.spec["remote_candidates"] = [
            {"access_mode": mode, "available": True, "slurm": True, "target_identity": platform_target,
             "base_dir": "/remote/work", "partitions": [self.partition]}
            for mode in ("scnet", "mcp")
        ]
        facts = {"deployment": "windows", "source": "fixture"}
        expected = "/remote/work/run01"
        for mode, failed in [("mcp", {}), ("scnet", {"mcp": "unavailable"}),
                             ("ssh", {"mcp": "unavailable", "scnet": "unavailable"})]:
            self.spec["provider_status"] = failed
            if mode == "ssh":
                with patch.object(auto_runsite, "load_connections", return_value=[]):
                    pending = self.choose(facts)
                self.assertEqual(pending["next_action"], "ask_ssh_connection")
                self.assertEqual({field["label"] for field in pending["fields"]},
                                 {"hostname", "user"})
                self.spec["ssh_connection"] = {"hostname": "workbench.example", "user": "runner",
                                               "port": 2222, "remote_work_dir": "~/work"}
            response = {"reachable": True, "accelerators": ["SLURM:yes"], "home_dir": "/remote",
                        "partitions": ["gpu*|gpu:a100:4|up|8"]}
            with patch.object(auto_runsite, "probe_connection", return_value=response):
                result = self.choose(facts)
            self.assertEqual(result["execution_profile"]["access_mode"], mode)
            self.assertEqual(result["execution_target"]["remote_work_dir"], expected)
            provider = "ssh" if mode == "ssh" else "scnet"
            self.assertEqual(json.loads(self.config.read_text())["runtime"][provider]["remote_work_dir"], expected)
            if mode == "ssh":
                self.assertEqual(result["execution_target"]["ssh_destination"], "runner@workbench.example")
                self.assertEqual(json.loads(self.config.read_text())["runtime"]["ssh"]["port"], 2222)

    def test_windows_checks_higher_priority_provider_before_using_candidates(self):
        self.spec["remote_candidates"] = [
            {"access_mode": "scnet", "available": True, "slurm": True, "partitions": [self.partition],
             "target_identity": {"kind": "scnet", "region": "region1", "cluster": "cluster1"}},
        ]
        result = self.choose({"deployment": "windows", "source": "fixture"})
        self.assertEqual((result["status"], result["access_mode"]), ("partial", "mcp"))
        self.assertFalse(self.config.exists())

    def test_workstation_without_local_slurm_uses_remote_workspace(self):
        self.spec["provider_status"] = {"mcp": "unavailable", "scnet": "unavailable"}
        self.spec["ssh_connection"] = {"hostname": "workbench.example", "user": "runner"}
        response = {"reachable": True, "accelerators": ["SLURM:yes"], "home_dir": "/remote/runner",
                    "partitions": ["gpu*|gpu:a100:4|up|8"]}
        facts = {**self.local, "deployment": "unknown", "slurm": False, "devices": {}}
        with patch.object(auto_runsite, "probe_connection", return_value=response):
            result = self.choose(facts)
            self.assertEqual(result["execution_target"]["remote_work_dir"], "/remote/runner/workspace/run01")
            response["home_dir"] = "/relocated/runner"
            resumed = self.choose({"deployment": "windows", "source": "fixture"})
        self.assertEqual(resumed["execution_target"]["remote_work_dir"], "/remote/runner/workspace/run01")

    def test_remote_platform_uses_target_home_workspace_without_site_root(self):
        self.spec["remote_candidates"] = [
            {"access_mode": "mcp", "available": True, "slurm": True, "partitions": [self.partition],
             "target_identity": {"kind": "scnet", "region": "region1", "cluster": "cluster1"}},
        ]
        facts = {"deployment": "windows", "source": "fixture"}
        pending = self.choose(facts)
        self.assertEqual(pending["missing_fields"], ["home_dir"])
        self.spec["remote_candidates"][0]["home_dir"] = "/platform/runner"
        result = self.choose(facts)
        self.assertEqual(result["execution_target"]["remote_work_dir"], "/platform/runner/workspace/run01")

    def test_windows_requests_one_choice_between_equivalent_targets(self):
        self.spec["remote_candidates"] = [
            {"access_mode": "mcp", "available": True, "slurm": True,
             "target_identity": {"kind": "scnet", "region": "region1", "cluster": name},
             "base_dir": "/remote/work", "partitions": [self.partition]}
            for name in ("first", "second")
        ]
        facts = {"deployment": "windows", "source": "fixture"}
        pending = self.choose(facts)
        self.assertEqual(pending["next_action"], "choose_remote_target")
        self.assertFalse(self.config.exists())
        self.spec["selected_remote_target"] = pending["choices"][1]["target_identity"]
        chosen = self.choose(facts)
        self.assertEqual(chosen["target_identity"]["cluster"], "second")
        self.assertEqual(chosen["execution_target"]["remote_work_dir"], "/remote/work/run01")
        self.assertEqual(self.choose(facts)["execution_target"]["remote_work_dir"], "/remote/work/run01")

    def test_unknown_submission_preserves_current_provider(self):
        facts = {"deployment": "windows", "source": "fixture"}
        self.spec["submission_failures"] = [{"access_mode": "mcp", "submission_state": "unknown"}]
        result = self.choose(facts)
        self.assertEqual(result["next_action"], "observe_original_submission")
        self.assertFalse(self.config.exists())
        self.spec["submission_failures"][0]["submission_state"] = "not_submitted"
        result = self.choose(facts)
        self.assertEqual((result["next_action"], result["access_mode"]), ("probe_remote", "scnet"))


class InstallerSSHTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.task = Path(directory.name)
        self.state = self.task / ".onescience"
        self.config = self.state / "onescience.json"
        self.site_receipt = self.state / "runsite_result.json"
        self.site_request = self.state / "runsite_request.json"
        self.ssh_config = self.task / "ssh" / "config"
        self.ssh_config.parent.mkdir()
        self.request = self.task / "installer-request.json"
        self.addCleanup(patch.stopall)
        patch.object(auto_runsite, "default_ssh_config_path", return_value=self.ssh_config).start()
        self.ssh = patch("ssh_config.subprocess.run", side_effect=self.fake_ssh).start()

    def fake_ssh(self, argv, **kwargs):
        self.assertEqual(argv[0], "ssh")
        if argv[1] == "-G":
            return subprocess.CompletedProcess(argv, 0, "hostname login.example\nuser runner\nport 2222\n", "")
        self.assertNotIn("sinfo", kwargs["input"])
        self.assertIn("ONESCIENCE_SSH_HOME", kwargs["input"])
        return subprocess.CompletedProcess(argv, 0, "ONESCIENCE_SSH_HOME=/home/runner\n", "")

    def run_request(self, **values):
        request = {"purpose": "installer_ssh", "resume_target": "installer", "resume_phase": "package_probe",
                   **values}
        self.request.write_text(json.dumps(request), encoding="utf-8")
        output = StringIO()
        with redirect_stdout(output):
            auto_runsite.cmd_auto(SimpleNamespace(task_dir=self.task, config_path=None, inspect=False,
                                                  verify=False, input=self.request))
        return json.loads(output.getvalue())

    def select_over_ssh(self, connections=(), **values):
        request = {"task_name": "run01", "accelerator_kind": "gpu", "environment_mode": "direct",
                   "provider_status": {"mcp": "unavailable", "scnet": "unavailable"}, **values}
        source = self.task / "site-request.json"
        source.write_text(json.dumps(request), encoding="utf-8")
        output = StringIO()
        observation = {"reachable": True, "accelerators": ["SLURM:yes"], "home_dir": "/home/runner",
                       "partitions": ["gpu*|gpu:a100:4|up|8"]}
        with redirect_stdout(output), \
             patch.object(auto_runsite, "local_facts", return_value={"deployment": "windows", "source": "fixture"}), \
             patch.object(auto_runsite, "load_connections", return_value=connections), \
             patch.object(auto_runsite, "probe_connection", return_value=observation), \
             patch.object(auto_runsite, "resolve_identity", return_value=None):
            auto_runsite.cmd_auto(SimpleNamespace(task_dir=self.task, config_path=None, inspect=False,
                                                  verify=False, input=source))
        return json.loads(output.getvalue())

    def assert_remote_directory(self, result, expected):
        self.assertEqual(result["status"], "success", result)
        self.assertEqual(result["execution_target"]["remote_work_dir"], expected)
        runtime = json.loads(self.config.read_text())["runtime"]
        self.assertEqual(runtime["ssh"]["remote_work_dir"], expected)
        self.assertNotIn("work_dir", runtime["ssh"])

    def test_single_alias_in_include_waits_for_selection_then_writes_task_config(self):
        self.ssh_config.write_text("Host * !ignored\nInclude conf.d/*.conf\n", encoding="utf-8")
        included = self.ssh_config.parent / "conf.d" / "site.conf"
        included.parent.mkdir()
        included.write_text("Host=workbench # login host\n", encoding="utf-8")
        pending = self.run_request()
        self.assertEqual(pending["next_action"], "choose_remote_target")
        self.assertEqual([choice["name"] for choice in pending["choices"]], ["workbench"])
        self.assertFalse(self.config.exists())
        self.ssh.assert_not_called()

        result = self.run_request(selected_ssh_host="workbench")
        self.assertEqual((result["status"], result["resume_phase"]), ("success", "package_probe"))
        ssh = json.loads(self.config.read_text())["runtime"]["ssh"]
        self.assertEqual((ssh["hostname"], ssh["user"], ssh["port"]), ("login.example", "runner", 2222))
        self.assertEqual(ssh["config_alias"], "workbench")
        self.assertNotIn("remote_work_dir", ssh)
        self.assertEqual(self.ssh.call_args.args[0][-3:], ["workbench", "bash", "-ls"])
        self.assert_remote_directory(self.select_over_ssh(), "/home/runner/workspace/run01")

    def test_manual_form_connection_error_and_cancel_leave_task_unchanged(self):
        self.ssh_config.write_text("Host *\n", encoding="utf-8")
        pending = self.run_request()
        self.assertEqual(pending["next_action"], "ask_ssh_connection")
        self.assertIn("identity_file", {field["label"] for field in pending["fields"]})
        self.ssh.side_effect = None
        self.ssh.return_value = subprocess.CompletedProcess("ssh", 255, "", "Permission denied (publickey)")
        connection = {"hostname": "login.example", "user": "runner"}
        failed = self.run_request(ssh_connection=connection)
        self.assertEqual((failed["next_action"], failed["reason"]),
                         ("ask_ssh_connection", "Permission denied (publickey)"))
        self.assertEqual(self.run_request(cancelled=True)["next_action"], "await_ssh_connection")
        self.assertFalse(self.config.exists())
        self.ssh.side_effect = self.fake_ssh
        self.assertEqual(self.run_request(ssh_connection=connection)["status"], "success")
        self.assertNotIn("-i", self.ssh.call_args.args[0])

    def test_explicit_installer_work_root_is_only_used_when_selecting_the_site(self):
        connection = {"hostname": "login.example", "user": "runner"}
        result = self.run_request(ssh_connection={**connection, "remote_work_dir": "~"})
        self.assertEqual(result["status"], "success")
        self.assertNotIn("remote_work_dir", result["execution_target"])
        self.assertNotIn("remote_work_dir", json.loads(self.config.read_text())["runtime"]["ssh"])
        self.assertEqual(self.run_request(ssh_connection=connection)["status"], "success")
        registered = [{"name": "workbench", "host": "login.example", "user": "runner", "remote_work_dir": "~/work"}]
        selected = self.select_over_ssh(connections=registered, ssh_connection={"host": "workbench"})
        self.assert_remote_directory(selected, "/home/runner/run01")
        self.assert_remote_directory(self.select_over_ssh(), "/home/runner/run01")

    def test_installer_preserves_binding_and_selection_can_explicitly_change_it(self):
        connection = {"hostname": "login.example", "user": "runner"}
        initial = "/home/runner/workspace/run01"
        self.assert_remote_directory(self.select_over_ssh(ssh_connection=connection), initial)
        prior_config, prior_receipt = self.config.read_bytes(), self.site_receipt.read_bytes()
        override = {**connection, "remote_work_dir": "~/custom"}
        conflict = self.run_request(ssh_connection=override)
        self.assertEqual(conflict["next_action"], "ask_ssh_connection")
        self.assertIn("remote_work_dir_already_bound", conflict["reason"])
        self.assertEqual(self.config.read_bytes(), prior_config)
        self.assertEqual(self.site_receipt.read_bytes(), prior_receipt)
        self.assert_remote_directory(self.run_request(ssh_connection=connection), initial)
        self.assert_remote_directory(self.select_over_ssh(ssh_connection=override), initial)
        self.assert_remote_directory(self.select_over_ssh(ssh_connection=override, rebind_remote_directory=True),
                                     "/home/runner/custom/run01")

    def test_verification_detects_path_mismatch_even_with_valid_config_digest(self):
        connection = {"hostname": "login.example", "user": "runner"}
        selected = self.select_over_ssh(ssh_connection=connection)
        config = json.loads(self.config.read_text())
        config["runtime"]["ssh"]["remote_work_dir"] = "/home/runner/custom"
        auto_runsite.write_json(self.config, config)
        selected["config_sha256"] = auto_runsite.training_config_digest(config, selected)
        auto_runsite.write_json(self.site_receipt, selected)
        with self.assertRaisesRegex(ValueError, "remote task directory"):
            auto_runsite.verify_handoff(selected, self.task, self.config)
        self.assert_remote_directory(self.select_over_ssh(ssh_connection=connection), "/home/runner/workspace/run01")

    def test_platform_site_keeps_original_request_target_and_submit_config(self):
        target = {"kind": "scnet", "region": "region1", "cluster": "cluster1"}
        profile = {"run_site": "remote", "execution_mode": "slurm", "access_mode": "mcp"}
        runtime = {"execution_profile": profile, "target": {}, "environment": {},
                   "script": {"work_dir": str(self.task)}, "cluster": [{"partition": "gpu"}],
                   "shared_roots": {"target_identity": target, "roots": {}},
                   "scnet": {"region": "region1", "remote_work_dir": "/remote/run01"},
                   "conda": {"enabled": True, "env_name": "myenv"}}
        config = {"runtime": runtime}
        request = {"run_site": "remote", "accelerator_kind": "gpu"}
        receipt = {"status": "success", "config_path": str(self.config), "task_dir": str(self.task),
                   "target_identity": target, "execution_profile": profile,
                   "execution_target": {"provider": "mcp", "remote_work_dir": "/remote/run01"},
                   "request_sha256": auto_runsite.json_digest(request),
                   "config_sha256": auto_runsite.training_config_digest(config)}
        for path, payload in ((self.config, config), (self.site_request, request), (self.site_receipt, receipt)):
            auto_runsite.write_json(path, payload)

        self.assertEqual(self.run_request()["target_identity"], target)
        result = self.run_request(ssh_connection={"hostname": "login.example", "user": "runner"})
        self.assertEqual(result["status"], "success")
        updated = json.loads(self.config.read_text())["runtime"]
        ssh = updated.pop("ssh")
        self.assertEqual(ssh["target_identity"], target)
        self.assertNotIn("remote_work_dir", ssh)
        self.assertEqual(updated, runtime)
        verified = json.loads(self.site_receipt.read_text())
        auto_runsite.verify_handoff(verified, self.task, self.config)
        self.assertNotEqual(verified.pop("config_sha256"), receipt.pop("config_sha256"))
        self.assertEqual(verified, receipt)
        self.assertEqual(json.loads(self.site_request.read_text()), request)


if __name__ == "__main__":
    unittest.main()

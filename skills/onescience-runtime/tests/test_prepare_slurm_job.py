import hashlib
import json
import os
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import prepare_slurm_job as preparation


class SlurmPreparationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.task = Path(self.tmp.name)
        self.identity = {"kind": "local", "host": "login"}
        first = {"partition": "first", "gpu_type": "dcu", "nodes": 1, "gpus_per_node": 1,
                 "cpus_per_task": 8, "ntasks_per_node": 1, "memory": "16G", "time_limit": "02:00:00",
                 "slurm_limits": {"max_mem_per_cpu_mib": 3888}}
        self.runtime = {"execution_profile": {"run_site": "local", "execution_mode": "slurm", "access_mode": ""},
                        "target": {"accelerator_kind": "dcu"},
                        "conda": {"enabled": True, "activate_script": "conda activate /bound/env"},
                        "cluster": [first, {**first, "partition": "second"}]}
        self.busy = "NodeName=n1 Partitions=first State=ALLOCATED CPUTot=32 CPUAlloc=32 RealMemory=64000 AllocMem=16000 Gres=dcu:Hygon:1"
        self.idle = "NodeName=n2 Partitions=second State=IDLE CPUTot=32 CPUAlloc=0 RealMemory=64000 AllocMem=0 Gres=dcu:Hygon:1"

    def choose(self, nodes, request=None, selected=None):
        states = subprocess.CompletedProcess([], 0, "first*|up\nsecond|up\n", "")
        facts = subprocess.CompletedProcess([], 0, nodes, "")
        with patch.object(preparation, "command", side_effect=[states, facts]):
            return preparation.choose(self.runtime, request or {}, self.identity, self.task, selected)

    def test_overlay_startup_guard_checks_inputs_and_allocated_devices_before_entry(self):
        (self.task / "torch.py").write_text(
            "from types import SimpleNamespace\n"
            "version = SimpleNamespace(hip='fixture')\n"
            "cuda = SimpleNamespace(init=lambda: None, device_count=lambda: 1)\n"
        )
        dataset = self.task / "shared sample.nc"
        dataset.write_bytes(b"sample")
        cases = [(dataset, 1, True), (self.task / "missing.nc", 1, False), (dataset, 2, False)]
        for path, devices, launches in cases:
            with self.subTest(path=path, devices=devices):
                guard = preparation.render_startup_guard(sys.executable, ["torch", "torch"], [str(path)],
                                                          "dcu", devices)
                command = guard + '\nprintf "training invoked\\n"'
                result = subprocess.run(["bash", "-c", command], env={**os.environ, "PYTHONPATH": str(self.task)},
                                        capture_output=True, text=True)
                self.assertEqual(result.returncode == 0, launches, result.stderr)
                self.assertEqual("training invoked" in result.stdout, launches)

    def test_selects_idle_candidate_and_renders_bound_conda_and_dcu_modules(self):
        request = {"autonomous_mode": True, "resource_requirements": {"device_memory_gib": 16}}
        result = self.choose(self.busy + "\n" + self.idle, request)
        self.assertEqual(result["job_cluster"]["partition"], "second")
        script = self.task / "run_job.slurm"
        preparation.render_dcu(script, {"runtime": self.runtime}, result, "train.py", ["--name", "with space"])
        text = script.read_text()
        self.assertIn("conda activate /bound/env", text)
        self.assertIn("module load sghpc-mpi-gcc/26.3\nmodule load sghpcdas/25.6", text)
        self.assertLess(text.index('source "$ROCM_PATH/cuda/env.sh"'), text.index("conda activate /bound/env"))
        self.assertLess(text.index("torch.cuda.init()"), text.index("python train.py"))
        self.assertIn("python train.py --name 'with space'", text)
        subprocess.run(["bash", "-n", script], check=True)

    def test_dcu_training_waits_for_overlay_base_before_rendering(self):
        skills = Path(__file__).resolve().parents[2]
        with patch.object(sys, "path", sys.path.copy()):
            sys.path.insert(0, str(skills / "onescience-installer/scripts"))
            import task_environment as installer

            runsite = installer.runsite_helpers()
        from environment_mode import BASE_ACTIVATORS

        profiles = {
            base: {"base_environment": base, "detect": ["manager", "{overlay_name}"],
                   "create": ["manager", "{overlay_name}"], "install": ["manager", "{overlay_name}", "{packages}"]}
            for base in BASE_ACTIVATORS
        }
        request = self.task / "request.json"
        job = {"accelerator_kind": "dcu", "execution_mode": "slurm",
               "job_resources": {"gpus_per_node": 1, "memory": "16G"},
               "environment_profiles": {"overlay": profiles}}
        args = SimpleNamespace(task_dir=str(self.task), config_path=None, input=str(request), verify=False, inspect=False)
        facts = {"deployment": "login", "source": "fixture", "host": "login", "slurm": True, "cpu_arch": "x86_64",
                 "partitions": [{"partition": "second", "gpu_type": "dcu", "nodes": 2, "gpus_per_node": 1}]}
        request.write_text(json.dumps(job))
        paths = self.task / ".onescience"
        script = self.task / "run_job.slurm"
        base = "flagos-onescience"
        with patch.object(runsite, "local_facts", return_value=facts), \
                patch.object(runsite, "command", return_value="runner"), redirect_stdout(StringIO()):
            runsite.cmd_auto(args)
            pending = json.loads((paths / "runsite_result.json").read_text())
            self.assertEqual(pending["next_action"], "choose_base_environment")
            self.assertEqual({item["base_environment"] for item in pending["candidates"]}, set(profiles))
            with self.assertRaisesRegex(ValueError, "successful Runsite handoff"):
                installer.read_runsite(runsite, self.task)
            with patch.object(preparation, "command") as scheduler:
                result = preparation.prepare(self.task, {}, script=script, entry="scripts/train.py")
                self.assertEqual(result["next_action"], "onescience-runsite")
                scheduler.assert_not_called()
            self.assertFalse(script.exists())
            request.write_text(json.dumps({**job, "base_environment": base}))
            runsite.cmd_auto(args)

        _, _, site = installer.read_runsite(runsite, self.task)
        self.assertEqual(site["target_identity"], pending["target_identity"])
        self.assertEqual(site["execution_profile"]["execution_mode"], "slurm")
        self.assertEqual(site["execution_target"]["base_environment"], base)
        binding = {"account": "runner", "base_environment": base, "overlay_name": f"runner-{base}",
                   "use_overlay": True, "activation_script": BASE_ACTIVATORS[base], "python": sys.executable}
        installer.bind_environment(runsite, self.task, {
            "status": "success", "environment_mode": "overlay", "site_config_sha256": site["config_sha256"],
            "environment_selection_sha256": site["environment_selection_sha256"],
            "overlay": binding, "probe": {"status": "success", "python": sys.executable},
        })
        states = subprocess.CompletedProcess([], 0, "second|up\n", "")
        nodes = subprocess.CompletedProcess([], 0, self.idle, "")
        with patch.object(preparation, "command", side_effect=[states, nodes]):
            result = preparation.prepare(self.task, {}, script=script, entry="scripts/train.py")
        self.assertEqual(result["status"], "resolved", result)
        self.assertEqual(result["job_cluster"]["partition"], "second")
        launch = json.loads(script.with_suffix(".slurm.launch.json").read_text())
        self.assertEqual(launch["template"], "overlay/slurm_dcu.sh")
        self.assertIn(f"source {BASE_ACTIVATORS[base]} --overlay runner-{base}", script.read_text())
        subprocess.run(["bash", "-n", script], check=True)

    def test_all_busy_returns_choices_and_selected_queue_can_wait(self):
        busy_nodes = self.busy + "\n" + self.idle.replace("State=IDLE", "State=ALLOCATED")
        for autonomous_mode in (False, True):
            with self.subTest(autonomous_mode=autonomous_mode):
                request = {"autonomous_mode": autonomous_mode}
                result = self.choose(busy_nodes, request)
                self.assertEqual(result["status"], "partial")
                self.assertEqual(result["next_action"], "choose_slurm_partition")
                self.assertEqual([row["partition"] for row in result["candidates"]], ["first", "second"])
                self.assertEqual([row["available_nodes"] for row in result["candidates"]], [0, 0])

                queued = self.choose(busy_nodes, request, selected="second")
                self.assertEqual(queued["status"], "resolved")
                self.assertEqual(queued["job_cluster"]["partition"], "second")
                self.assertEqual(queued["selection"]["available_nodes"], 0)

    def test_only_compatible_busy_queue_can_wait(self):
        self.runtime["cluster"] = self.runtime["cluster"][:1]
        result = self.choose(self.busy)
        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["job_cluster"]["partition"], "first")
        self.assertEqual(result["selection"]["available_nodes"], 0)

    def test_explicit_partition_can_wait_when_another_partition_has_capacity(self):
        request = {"job_resources": {"partition": "first"}}
        result = self.choose(self.busy + "\n" + self.idle, request)
        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["job_cluster"]["partition"], "first")
        self.assertEqual(result["selection"]["available_nodes"], 0)

    def test_memory_cap_checks_the_requested_cpu_count(self):
        self.runtime["cluster"] = self.runtime["cluster"][1:]
        result = self.choose(self.idle, {"job_resources": {"memory": "32G"}})
        self.assertEqual(result["conflicts"][0]["conflicts"][0]["maximum"], "31104M")
        self.assertEqual(self.choose(self.idle)["job_cluster"]["partition"], "second")

    def test_device_type_comes_from_the_configured_resource(self):
        candidate = self.runtime["cluster"][0]
        result = preparation.resolve_candidate(candidate, {"job_resources": {"gpu_type": "gpu"}}, self.identity)
        self.assertEqual(result["status"], "conflict")
        self.assertEqual(result["job_cluster"]["gpu_type"], candidate["gpu_type"])
        self.assertEqual(result["job_cluster"]["cpus_per_task"], candidate["cpus_per_task"])
        self.assertEqual(result["job_cluster"]["memory"], candidate["memory"])

    def test_cluster_object_is_rejected_before_scheduler_query(self):
        self.runtime["cluster"] = self.runtime["cluster"][0]
        with patch.object(preparation, "command") as scheduler:
            with self.assertRaisesRegex(ValueError, "runtime.cluster must be an array"):
                preparation.choose(self.runtime, {}, self.identity, self.task)
        scheduler.assert_not_called()

    def test_missing_config_and_conda_route_without_scheduler_query(self):
        with patch.object(preparation, "command") as scheduler:
            self.assertEqual(preparation.prepare(self.task, {})["next_action"], "onescience-runsite")
            config = self.task / ".onescience/onescience.json"
            config.parent.mkdir()
            config.write_text(json.dumps({"runtime": {"cluster": self.runtime["cluster"]}}))
            self.assertEqual(preparation.prepare(self.task, {})["next_action"], "onescience-installer")
        scheduler.assert_not_called()

    def test_verified_task_configuration_drives_preparation(self):
        from job_lifecycle import verify_slurm_queue

        runsite_scripts = Path(__file__).resolve().parents[2] / "onescience-runsite/scripts"
        sys.path.insert(0, str(runsite_scripts))
        from auto_runsite import training_config_digest

        config_path = self.task / ".onescience/onescience.json"
        config_path.parent.mkdir()
        config = {"runtime": {**self.runtime, "environment": {}, "shared_roots": {},
                              "script": {"work_dir": str(self.task)}}}
        config_path.write_text(json.dumps(config))
        config_path.with_name("runsite_result.json").write_text(json.dumps({
            "status": "success", "task_dir": str(self.task), "config_path": str(config_path),
            "config_sha256": training_config_digest(config), "target_identity": self.identity,
        }))

        states = subprocess.CompletedProcess([], 0, "first*|up\nsecond|up\n", "")
        nodes = subprocess.CompletedProcess([], 0, self.busy + "\n" + self.idle, "")
        with patch.object(preparation, "command", side_effect=[states, nodes]):
            result = preparation.prepare(self.task, {})
        self.assertEqual(result["status"], "resolved")
        resolution = self.task / "job_resources.json"
        resolution.write_text(json.dumps(result))
        preflight = self.task / "preflight.json"
        preflight.write_text(json.dumps({"preflight_result": {"status": "passed", "environment_evidence": {
            "config_sha256": training_config_digest(config), "target_identity": self.identity,
        }}}))
        script_path = Path("run_job.slurm")
        with patch.object(preparation, "command") as scheduler:
            with self.assertRaisesRegex(ValueError, "differs from the current site or request"):
                preparation.prepare(self.task, {"job_resources": {"cpus_per_task": 9}},
                                    resolution_path=resolution, preflight_path=preflight, script=script_path)
            self.assertFalse((self.task / script_path).exists())
            preparation.prepare(self.task, {}, resolution_path=resolution, preflight_path=preflight,
                                script=script_path, entry="train.py")
            scheduler.assert_not_called()
        job = {"channel": "local_slurm", "resource_resolution_path": resolution.name,
               "resource_resolution_sha256": hashlib.sha256(resolution.read_bytes()).hexdigest()}
        script = (self.task / "run_job.slurm").read_text()
        with self.assertRaisesRegex(ValueError, "rendered Slurm partition"):
            verify_slurm_queue(self.task, job, script.replace("#SBATCH -p second", "#SBATCH -p first"))
        verify_slurm_queue(self.task, job, script)
        self.assertEqual(job["slurm_partition"], "second")
        with TemporaryDirectory() as directory:
            work = Path(directory)
            external = work / "job_resources.json"
            external.write_bytes(resolution.read_bytes())
            receipt = work / "installer.json"
            receipt.write_bytes(preflight.read_bytes())
            preparation.prepare(self.task, {}, resolution_path=external, preflight_path=receipt,
                                script=work / script_path, entry="train.py")
            verify_slurm_queue(self.task, {**job, "resource_resolution_path": str(external)},
                               (work / script_path).read_text())


if __name__ == "__main__":
    unittest.main()

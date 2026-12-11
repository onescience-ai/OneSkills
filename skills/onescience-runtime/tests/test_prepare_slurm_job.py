import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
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

    def test_selects_idle_candidate_and_renders_bound_conda_and_dcu_modules(self):
        result = self.choose(self.busy + "\n" + self.idle, {"resource_requirements": {"device_memory_gib": 16}})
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

    def test_all_busy_returns_choices_and_selected_queue_can_wait(self):
        busy_nodes = self.busy + "\n" + self.idle.replace("State=IDLE", "State=ALLOCATED")
        result = self.choose(busy_nodes)
        self.assertEqual(result["next_action"], "choose_slurm_partition")
        self.assertEqual([row["partition"] for row in result["candidates"]], ["first", "second"])
        self.assertEqual(self.choose(busy_nodes, selected="first")["job_cluster"]["partition"], "first")

    def test_memory_cap_checks_the_requested_cpu_count(self):
        self.runtime["cluster"] = self.runtime["cluster"][1:]
        result = self.choose(self.idle, {"job_resources": {"memory": "32G"}})
        self.assertEqual(result["conflicts"][0]["conflicts"][0]["maximum"], "31104M")
        self.assertEqual(self.choose(self.idle)["job_cluster"]["partition"], "second")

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
            result = preparation.prepare(self.task, {}, script=Path("run_job.slurm"), entry="train.py")
        self.assertEqual(result["status"], "resolved")
        resolution = self.task / "job_resources.json"
        resolution.write_text(json.dumps(result))
        job = {"channel": "local_slurm", "resource_resolution_path": resolution.name,
               "resource_resolution_sha256": hashlib.sha256(resolution.read_bytes()).hexdigest()}
        script = (self.task / "run_job.slurm").read_text()
        with self.assertRaisesRegex(ValueError, "rendered Slurm partition"):
            verify_slurm_queue(self.task, job, script.replace("#SBATCH -p second", "#SBATCH -p first"))
        verify_slurm_queue(self.task, job, script)
        self.assertEqual(job["slurm_partition"], "second")


if __name__ == "__main__":
    unittest.main()

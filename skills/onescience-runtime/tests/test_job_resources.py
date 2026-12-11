import copy
import importlib.util
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "scripts/resolve_job_resources.py"
spec = importlib.util.spec_from_file_location("job_resources", SCRIPT)
resources = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resources)


class JobResourceTests(unittest.TestCase):
    def setUp(self):
        self.spec = {
            "cluster": {"partition": "gpu", "gpu_type": "gpu:a100", "nodes": 1,
                        "gpus_per_node": 1, "ntasks_per_node": 1, "cpus_per_task": 4,
                        "memory": "32GB", "time_limit": "01:00:00"},
            "default_fields": ["nodes", "gpus_per_node", "memory", "time_limit"],
            "target_identity": {"kind": "scnet", "region": "region-a", "cluster": "cluster-a"},
            "resource_requirements": {"slurm": {"gpus_per_node": 2, "memory": "64G"},
                                      "device_memory_gib": 40},
            "site_facts": {"scope": "target_partition", "source": "verified target inventory",
                           "target_identity": {"kind": "scnet", "region": "region-a", "cluster": "cluster-a"},
                           "partition": "gpu", "gpu_type": "gpu:a100",
                           "device_memory_gib": 80, "limits": {"gpus_per_node": 4, "memory": "128G"}},
        }

    def test_job_merge_preserves_inputs_and_separates_host_and_device_memory(self):
        original = copy.deepcopy(self.spec)
        result = resources.resolve(self.spec)
        self.assertEqual(result["status"], "resolved")
        self.assertEqual(result["job_cluster"]["memory"], "64G")
        self.assertEqual(result["device_memory_gib"], 40)
        self.assertEqual(result["job_cluster"]["gpus_per_node"], 2)
        self.assertEqual(result["sources"]["partition"], "protected_config")
        self.assertEqual(self.spec, original)

    def test_explicit_topology_conflict_and_unlabelled_config_are_protected(self):
        self.spec["job_resources"] = {"gpus_per_node": 1}
        self.assertEqual(resources.resolve(self.spec)["status"], "conflict")
        del self.spec["job_resources"]
        self.spec["default_fields"] = []
        result = resources.resolve(self.spec)
        self.assertEqual(result["job_cluster"]["gpus_per_node"], 1)
        self.assertTrue(result["conflicts"])

    def test_more_cards_than_bound_training_topology_also_conflicts(self):
        self.spec["job_resources"] = {"gpus_per_node": 4}
        self.assertEqual(resources.resolve(self.spec)["status"], "conflict")

    def test_login_gpu_capacity_is_never_target_evidence(self):
        self.spec["site_facts"].update(scope="submission_host", device_memory_gib=8)
        result = resources.resolve(self.spec)
        self.assertEqual(result["status"], "resolved")
        self.assertIn("target_device_memory_unverified", result["pending_checks"])
        self.assertIn("target_site_limits_unverified", result["pending_checks"])
        self.spec["site_facts"].update(scope="target_node")
        self.assertEqual(resources.resolve(self.spec)["status"], "conflict")

    def test_missing_source_does_not_verify_target_capacity(self):
        del self.spec["site_facts"]["source"]
        self.assertTrue(resources.resolve(self.spec)["pending_checks"])

    def test_user_budget_and_target_limits_both_apply(self):
        self.spec["user_limits"] = {"memory": "48G"}
        self.assertEqual(resources.resolve(self.spec)["conflicts"][0]["reason"], "user_limit")
        del self.spec["user_limits"]
        self.spec["site_facts"]["limits"]["memory"] = "48G"
        self.assertEqual(resources.resolve(self.spec)["conflicts"][0]["reason"], "site_limit")

    def test_missing_cpu_request_does_not_silently_choose_gpu_or_memory(self):
        self.spec = {"cluster": {"partition": "cpu", "gpus_per_node": 0}}
        result = resources.resolve(self.spec)
        self.assertEqual(result["status"], "incomplete")
        self.assertIn("memory", result["missing"])
        self.assertNotIn("gpu_type", result["missing"])

    def test_invalid_values_and_estimated_site_changes_are_rejected(self):
        for key, value in [("memory", "0"), ("memory", "-1G"), ("nodes", True),
                           ("time_limit", "00:60:00"), ("time_limit", "unlimited"),
                           ("time_limit", "1-24:00:00"), ("partition", "other")]:
            with self.subTest(key=key, value=value):
                current = copy.deepcopy(self.spec)
                current["resource_requirements"]["slurm"][key] = value
                with self.assertRaises(ValueError):
                    resources.resolve(current)
        self.spec["resource_requirements"]["device_memory_gib"] = float("nan")
        with self.assertRaises(ValueError):
            resources.resolve(self.spec)

    def test_device_memory_demand_cannot_resolve_to_a_cpu_only_job(self):
        self.spec["resource_requirements"]["slurm"].pop("gpus_per_node")
        self.spec["job_resources"] = {"gpus_per_node": 0}
        result = resources.resolve(self.spec)
        self.assertEqual(result["status"], "conflict")
        self.assertIn("device_requirement_without_accelerator", [item["reason"] for item in result["conflicts"]])

    def test_memory_and_walltime_units_compare_in_same_scope(self):
        self.assertEqual(resources.quantity("memory", "1G"), resources.quantity("memory", "1024"))
        self.assertEqual(resources.quantity("time_limit", "1-00:00:00"), resources.quantity("time_limit", "24:00:00"))

    def test_target_inventory_must_match_selected_partition_and_device(self):
        for field, value in [("partition", "other"), ("gpu_type", "gpu:v100")]:
            with self.subTest(field=field):
                current = copy.deepcopy(self.spec)
                current["site_facts"][field] = value
                self.assertIn("target_device_memory_unverified", resources.resolve(current)["pending_checks"])

    def test_same_partition_and_device_on_another_site_do_not_verify_capacity_or_limits(self):
        for key in ("region", "cluster"):
            with self.subTest(key=key):
                current = copy.deepcopy(self.spec)
                current["site_facts"]["target_identity"][key] = "other"
                current["site_facts"]["limits"]["memory"] = "1G"
                result = resources.resolve(current)
                self.assertFalse(result["conflicts"])
                self.assertIn("target_site_limits_unverified", result["pending_checks"])
                self.assertIn("target_device_memory_unverified", result["pending_checks"])

    def test_missing_identity_and_different_ssh_hosts_are_not_verified(self):
        del self.spec["site_facts"]["target_identity"]
        self.assertIn("target_device_memory_unverified", resources.resolve(self.spec)["pending_checks"])
        self.spec["target_identity"] = {"kind": "ssh", "host": "a"}
        self.spec["site_facts"]["target_identity"] = {"kind": "ssh", "host": "b"}
        self.assertIn("target_site_limits_unverified", resources.resolve(self.spec)["pending_checks"])
        self.spec["site_facts"]["target_identity"]["host"] = "a"
        self.assertFalse(resources.resolve(self.spec)["pending_checks"])

    def test_malformed_inputs_and_unsafe_tokens_fail_cleanly(self):
        for current in [[], {"cluster": []}, {"resource_requirements": {"slurm": []}},
                        {"default_fields": "memory"}, {"job_resources": {"partition": "$(id)"}},
                        {"site_facts": {"limits": []}}]:
            with self.subTest(current=current), self.assertRaises(ValueError):
                resources.resolve(current)
        self.assertEqual(resources.normalize("memory", "1.5G"), "1536M")

    def test_cli_result_renders_existing_slurm_template_without_submission(self):
        with tempfile.TemporaryDirectory() as directory:
            request = Path(directory) / "job_resource_input.json"
            request.write_text(json.dumps(self.spec))
            original = request.read_bytes()
            completed = subprocess.run([sys.executable, str(SCRIPT), "--input", str(request)],
                                       capture_output=True, text=True, check=True)
            result = json.loads(completed.stdout)
            self.assertFalse(result["pending_checks"])
            values = {"cluster." + key: str(value) for key, value in result["job_cluster"].items()}
            values.update({"script.job_name": "training-resource-check", "script.code_path": "train.py",
                           "backend.module_setup": "", "backend.device_visibility_export": "",
                           "conda.activate_script": "", "env_vars.ONESCIENCE_DATASETS_DIR": "/data",
                           "env_vars.ONESCIENCE_MODELS_DIR": "/models"})
            values["runtime.python"] = "python"
            template = (SCRIPT.parents[1] / "assets/templates/direct/slurm_gpu.sh").read_text()
            rendered = re.sub(r"\{([a-z_]+\.[A-Za-z_]+)\}", lambda match: values[match[1]], template)
            self.assertIn("#SBATCH --mem=64G", rendered)
            self.assertIn("#SBATCH --gres=gpu:a100:2", rendered)
            script = Path(directory) / "run_job.slurm"
            script.write_text(rendered)
            subprocess.run(["bash", "-n", str(script)], capture_output=True, check=True)
            self.assertEqual(request.read_bytes(), original)


if __name__ == "__main__":
    unittest.main()

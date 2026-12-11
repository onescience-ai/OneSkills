import copy
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import job_resource_guard as guard


class ResourceGuardTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.result = {"status": "resolved", "pending_checks": ["target_device_memory_unverified"],
                       "job_cluster": {"nodes": 1, "gpus_per_node": 2, "partition": "gpu", "gpu_type": "gpu:a100"},
                       "device_memory_gib": 40}
        self.script = self.root / "run_job.slurm"
        self.script.write_text("#!/bin/bash\nexport GUARD_ENV_READY=yes\n" + guard.MARKER + "\n"
                               + sys.executable + " -c \"from pathlib import Path; Path('trained').touch()\"\n")

    def fake_torch(self, free=80, count=2, hip=False):
        (self.root / "torch.py").write_text(
            "import os\nassert os.environ.get('GUARD_ENV_READY') == 'yes'\n"
            "class version:\n    hip = " + repr("6.0" if hip else None) + "\n"
            "class cuda:\n"
            "    @staticmethod\n    def is_available(): return True\n"
            "    @staticmethod\n    def device_count(): return " + str(count) + "\n"
            "    @staticmethod\n    def mem_get_info(index): return (" + str(free) + " * 1024**3, 80 * 1024**3)\n")

    def execute(self):
        env = {**os.environ, "PYTHONPATH": str(self.root)}
        return subprocess.run(["bash", str(self.script)], cwd=self.root, env=env,
                              capture_output=True, text=True)

    def test_attached_guard_stops_real_shell_before_training_on_insufficient_capacity(self):
        self.fake_torch(free=8)
        guard.attach(self.script, self.result, sys.executable)
        completed = self.execute()
        self.assertEqual(completed.returncode, 2)
        self.assertIn("insufficient free memory", completed.stderr)
        self.assertFalse((self.root / "trained").exists())

    def test_passed_guard_runs_entry_and_is_safe_to_reattach(self):
        self.fake_torch()
        guard.attach(self.script, self.result, sys.executable)
        before = self.script.read_bytes()
        guard.attach(self.script, self.result, sys.executable)
        self.assertEqual(self.script.read_bytes(), before)
        self.assertTrue(guard.verify_attachment(self.script, self.result))
        self.assertEqual(self.execute().returncode, 0)
        self.assertTrue((self.root / "trained").is_file())

    def test_allocated_card_count_and_backend_must_match(self):
        required = guard.requirements(self.result)
        for inventory in [{"backend": "cuda", "devices": [{"free_gib": 80}]},
                          {"backend": "hip", "devices": [{"free_gib": 80}] * 2}]:
            with self.subTest(inventory=inventory), patch.object(guard, "probe_devices", return_value=inventory):
                with self.assertRaises(ValueError):
                    guard.check(required)

    def test_multi_node_guard_runs_once_per_node_before_training(self):
        self.result["job_cluster"]["nodes"] = 2
        self.fake_torch()
        guard.attach(self.script, self.result, sys.executable)
        text = self.script.read_text()
        self.assertIn("srun --nodes=2 --ntasks=2 --ntasks-per-node=1 --kill-on-bad-exit=1", text)
        # Simulate srun returning a failure on one node; the training command must not run.
        text = text.replace("srun --nodes=2 --ntasks=2 --ntasks-per-node=1 --kill-on-bad-exit=1", "false")
        self.script.write_text(text)
        self.assertNotEqual(self.execute().returncode, 0)
        self.assertFalse((self.root / "trained").exists())

    def test_guard_cannot_defer_identity_or_site_limits_and_rejects_tampering(self):
        for check in ("target_identity_unverified", "target_site_limits_unverified"):
            with self.subTest(check=check), self.assertRaises(ValueError):
                guard.attach(self.script, {**self.result, "pending_checks": [check]})
        guard.attach(self.script, self.result)
        config = self.root / guard.CONFIG
        value = json.loads(config.read_text())
        value["device_memory_gib"] = 1
        config.write_text(json.dumps(value))
        with self.assertRaises(ValueError):
            guard.verify_attachment(self.script, self.result)
        guard.attach(self.script, self.result)
        (self.root / guard.SIDECAR).write_text("print('skipped')\n")
        with self.assertRaises(ValueError):
            guard.verify_attachment(self.script, self.result)

    def test_all_existing_templates_accept_guard_and_keep_valid_shell_syntax(self):
        templates = Path(__file__).resolve().parents[1] / "assets/templates"
        for template in sorted(templates.glob("*/slurm*.sh")):
            with self.subTest(template=template.relative_to(templates)):
                text = template.read_text()
                rendered = re.sub(r"\{([a-z_]+\.[A-Za-z_]+)\}", lambda m: "1", text)
                self.script.write_text(rendered)
                if template.name == "slurm_cpu.sh":
                    result = {"status": "resolved", "pending_checks": []}
                else:
                    result = copy.deepcopy(self.result)
                    if "multinode" in template.name:
                        result["job_cluster"]["nodes"] = 2
                guard.attach(self.script, result)
                guard.verify_attachment(self.script, result)
                subprocess.run(["bash", "-n", str(self.script)], check=True, capture_output=True)


if __name__ == "__main__":
    unittest.main()

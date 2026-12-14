import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import job_backend
import task_filesystem


class TaskFilesystemTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        self.root = self.base / "task"
        self.root.mkdir()
        self.peer = self.base / "peer"
        self.peer.write_text("private")
        self.data = self.base / "dataset"
        self.data.write_text("public input")
        self.policy = {"write_root": str(self.root), "read_only": [str(self.data)]}

    def test_rejects_escape_and_writable_external_alias(self):
        with self.assertRaisesRegex(ValueError, "working directory escapes"):
            task_filesystem.launcher(self.policy, str(self.base), ["/usr/bin/true"])
        (self.root / "linked").hardlink_to(self.peer)
        with patch.object(task_filesystem.shutil, "which", return_value="/usr/bin/bwrap"):
            with self.assertRaisesRegex(ValueError, "hard-linked file"):
                task_filesystem.launcher(self.policy, str(self.root), ["/usr/bin/true"])

    def test_denies_parent_mount_and_home_file(self):
        with self.assertRaisesRegex(ValueError, "parent directory"):
            task_filesystem.safe_read_mount(self.base, self.root, Path.home())
        with self.assertRaisesRegex(ValueError, "protected home"):
            task_filesystem.safe_read_mount(self.peer, self.root, self.base)

    def test_slurm_uses_guard_and_rejects_unhandled_paths(self):
        job = {"task_filesystem": self.policy, "channel": "local_slurm",
               "target": {"script": "run.sh", "work_dir": str(self.root)}}
        with self.assertRaisesRegex(ValueError, "multi-node"):
            job_backend.check_isolated_submission(job, "#SBATCH --nodes=2\n./run")
        with self.assertRaisesRegex(ValueError, "directive"):
            job_backend.check_isolated_submission(job, "#SBATCH --chdir=/home\n./run")
        self.assertIn("--policy", job_backend.isolated_command(job, ["/bin/bash", "run.sh"]))
        with self.assertRaisesRegex(ValueError, "provider"):
            job_backend.check_isolated_submission({**job, "channel": "scnet_mcp"}, "")

    def test_allocated_dcu_launch_supplies_account_without_hpc_directory(self):
        if not shutil.which("bwrap", path="/usr/bin:/bin"):
            self.skipTest("Bubblewrap is unavailable")
        policy = {**self.policy, "allocated_dcu": True}
        check = (
            "import os, pathlib, pwd, sys; "
            "assert pwd.getpwuid(os.getuid()).pw_dir == sys.argv[1]; "
            "assert not pathlib.Path('/etc/passwd').stat().st_mode & 0o222 "
            "or os.statvfs('/etc/passwd').f_flag & os.ST_RDONLY"
        )
        argv = [
            "task_filesystem.py", "--policy", json.dumps(policy), "--cwd", str(self.root),
            "--", "/usr/bin/python3", "-I", "-c", check, str(self.root / ".task-scratch"),
        ]
        with patch.object(task_filesystem, "allocated_dcu_devices", return_value=[]):
            with patch.object(sys, "argv", argv):
                self.assertEqual(task_filesystem.main(), 0)
        self.assertFalse((self.root / ".onescience" / "hpc").exists())

    def test_real_launch_isolates_files_or_refuses_to_start(self):
        if not shutil.which("bwrap", path="/usr/bin:/bin"):
            self.skipTest("Bubblewrap is unavailable")
        (self.root / "external-link").symlink_to(self.peer)
        (self.root / ".onescience").mkdir()
        command = r"""
import pathlib, subprocess, sys
root, peer, data = map(pathlib.Path, sys.argv[1:])
(root / 'started').write_text('ok')
assert data.read_text() == 'public input'
for candidate, action in ((peer, 'read'), (root / 'external-link', 'read'),
                          (data, 'write'), (root / '.onescience' / 'x', 'write')):
    try:
        candidate.read_text() if action == 'read' else candidate.write_text('blocked')
    except OSError:
        pass
    else:
        raise AssertionError(candidate)
subprocess.run(['/usr/bin/python3', '-c', 'import pathlib,sys; assert not pathlib.Path(sys.argv[1]).exists()',
                str(peer)], check=True)
"""
        result = subprocess.run(
            [sys.executable, "-I", str(SCRIPTS / "task_filesystem.py"), "--policy", json.dumps(self.policy),
             "--cwd", str(self.root), "--", "/usr/bin/python3", "-c", command,
             str(self.root), str(self.peer), str(self.data)],
            text=True, capture_output=True,
        )
        if "Operation not permitted" in result.stderr and "namespace" in result.stderr:
            self.assertNotEqual(result.returncode, 0)
            self.assertFalse((self.root / "started").exists())
            self.skipTest("Kernel disables user namespaces in this host")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.peer.read_text(), "private")
        self.assertEqual(self.data.read_text(), "public input")

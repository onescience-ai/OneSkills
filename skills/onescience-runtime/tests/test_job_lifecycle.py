import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import shlex
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

SKILLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(SKILLS / "onescience-runtime" / "scripts"))
sys.path.insert(0, str(SKILLS / "onescience-orchestrator" / "scripts"))

import job_backend as backend
import hpc_slurm
from job_lifecycle import Journal, read_passed_preflight, verify_launch_script, write
from resume_runtime_job import resume
from task_paths import task_state_path


class JobLifecycleTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.work = self.root / "work"
        self.work.mkdir()
        self.job = Journal(self.root, "task", "step", 1)
        self.spec = {
            "channel": "local_direct", "local_work_dir": "work",
            "target": {"script": "run.sh"}, "required_artifacts": ["output"],
            "preflight_passed": True, "preflight_status": "passed",
            "execution_readiness": "ready",
        }

    def wait_for(self, predicate):
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            job, _ = self.job.observe()
            if predicate(job):
                return job
            time.sleep(0.05)
        self.fail(f"job did not reach expected state: {self.job.load()}")

    def state(self, status="running"):
        write(self.root / ".onescience/task_state.json", {
            "task_id": "task", "status": "in_progress",
            "active_step": {"step_id": "step", "attempt": 1, "status": status,
                            "execution_skill": "onescience-runtime"},
        })

    def test_shared_workspace_recovers_each_task_with_external_work_directory(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        work = Path(directory.name)
        (work / "run.sh").write_text("echo running\n")
        spec = {**self.spec, "local_work_dir": str(work), "required_artifacts": []}

        def run(task_id):
            path = task_state_path(self.root, task_id, initialize=True)
            write(path, {"task_id": task_id, "active_step": {"step_id": "step", "status": "running"},
                         "constraints": [task_id], "task_filesystem_required": True})
            journal = Journal(self.root, task_id, "step", 1)
            record, _ = journal.submit(spec)
            return record

        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            first, second = pool.map(run, ("first", "second"))
        self.assertNotEqual(first["local_log_dir"], second["local_log_dir"])
        for record in (first, second):
            task_id = record["task_id"]
            self.assertEqual(resume(self.root, task_id=task_id)["constraints"], [task_id])
            self.assertEqual(record["local_work_dir"], str(work))
            journal = Journal(self.root, task_id, "step", 1)
            for _ in range(100):
                if journal.observe()[0]["execution_state"] == "succeeded":
                    break
                time.sleep(0.05)
            self.assertEqual(journal.load()["execution_state"], "succeeded")
        with self.assertRaisesRegex(ValueError, "task_id"):
            resume(self.root)

    def test_external_work_logs_and_manifest_survive_recovery(self):
        with tempfile.TemporaryDirectory(prefix="job with spaces ") as directory:
            work = Path(directory)
            logs = work / "custom logs"
            manifest = work / "resume.json"
            write(manifest, {})
            (work / "run.sh").write_text(
                'test "$ONESCIENCE_JOB_WORK_DIR" = "$PWD" || exit 2\n'
                'echo ready > "$ONESCIENCE_JOB_LOG_DIR/stdout.log"\n'
                'echo complete > output\n'
            )
            spec = {**self.spec, "local_work_dir": directory, "local_log_dir": str(logs),
                    "resume_manifest_path": str(manifest)}
            self.job.submit(spec)
            record = self.wait_for(lambda job: job["sync_status"] == "complete")
            self.assertIn(str(logs / "stdout.log"), record["logs"])
            self.assertEqual(record["resume_manifest_path"], str(manifest))
            self.assertEqual(self.job.submit(spec)[0]["marker"], record["marker"])
            self.assertEqual((work / "output").read_text().strip(), "complete")

    def test_external_receipt_still_requires_original_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "preflight.json"
            write(path, {"preflight_result": {"status": "passed"}})
            binding = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
            self.assertEqual(read_passed_preflight(self.root, binding)["status"], "passed")
            write(path, {"preflight_result": {"status": "passed", "updated": True}})
            with self.assertRaisesRegex(ValueError, "fingerprint"):
                read_passed_preflight(self.root, binding)
            with self.assertRaisesRegex(ValueError, "escapes"):
                read_passed_preflight(self.root, {**binding, "path": "../preflight.json"})

    def test_old_attempt_fingerprint_still_reattaches(self):
        state = self.root / ".onescience/task_state.json"
        state.parent.mkdir()
        policy = {"write_root": "/old/path"}
        write(state, {"task_id": "task", "task_filesystem": policy})
        with self.job.lock(create=True):
            record = self.job.new(self.spec)
        fields = {key: record[key] for key in ("channel", "owner", "local_work_dir", "target",
                  "resume_manifest_path", "required_artifacts", "budget", "parent", "requested_job_name",
                  "configuration_fingerprint", "local_log_dir")}
        fields["task_filesystem"] = policy
        record["task_filesystem"] = policy
        record["fingerprint"] = hashlib.sha256(json.dumps(fields, sort_keys=True).encode()).hexdigest()
        record["submission_state"] = "submitting"
        with self.job.lock(create=True):
            self.job.save(record)
        with patch.object(backend, "submit") as submit:
            with patch.object(self.job, "refresh", side_effect=lambda job: (job, False)):
                resumed, permitted = self.job.submit(self.spec)
                self.assertFalse(permitted)
                self.assertEqual(resumed["marker"], record["marker"])
                with self.assertRaisesRegex(ValueError, "coordinates changed"):
                    self.job.submit({**self.spec, "target": {"script": "other.sh"}})
        submit.assert_not_called()

    def test_slurm_ignores_legacy_policy(self):
        state = self.root / ".onescience/task_state.json"
        state.parent.mkdir()
        policy = {"write_root": str(self.root.resolve()), "read_only": [], "devices": []}
        write(state, {"task_id": "task", "task_filesystem_required": True, "task_filesystem": policy})
        (self.work / "run.sh").write_text("#!/bin/bash\n#SBATCH --nodes=1\nexit 0\n")
        with patch.object(backend, "submit", return_value={"job_id": "123", "cluster": None}) as submit:
            with patch.object(self.job, "refresh", side_effect=lambda record: (record, False)):
                record, _ = self.job.submit({**self.spec, "channel": "local_slurm"})
        self.assertNotIn("task_filesystem", record)
        self.assertEqual(record["submission_state"], "submitted")
        submit.assert_called_once()

    def test_native_slurm_preserves_multinode_request_and_hpc_probe(self):
        script = "#!/bin/bash\n#SBATCH --nodes=2\nexit 0\n"
        job = {"channel": "local_slurm", "target": {"script": "run.sh", "work_dir": str(self.work)},
               "marker": "marker", "job_name": "example", "identity": None}
        with patch.object(backend, "command", return_value=subprocess.CompletedProcess([], 0, "321")) as run:
            self.assertEqual(backend.submit(job, script)["job_id"], "321")
        self.assertNotIn("--nodes=1", run.call_args.args[1])
        wrapper = run.call_args.kwargs["stdin"]
        self.assertIn("#SBATCH --nodes=2", wrapper)
        self.assertIn("/bin/bash -- run.sh", wrapper)
        cluster = {"partition": "p", "cpus_per_task": 4, "memory": "4G", "time_limit": "01:00:00"}
        for action in ("probe", "run"):
            hpc = hpc_slurm.render(self.root, cluster, self.work, self.work / "receipt", action)
            self.assertIn(f"hpc_launch.py {action}", hpc)
            self.assertNotIn("--policy", hpc)

    def test_ssh_collection_reuses_credentials_and_attempt_log_directory(self):
        target = {"host": "worker", "work_dir": "/shared", "script": "run.sh",
                  "ssh_port": 2202, "ssh_identity_file": "/keys/key a"}
        with self.job.lock(create=True):
            record = self.job.new({**self.spec, "channel": "ssh_direct", "target": target})
        with patch.object(backend, "command", return_value=subprocess.CompletedProcess([], 0)) as run:
            self.job.sync(record)
        command = run.call_args.args[1]
        self.assertEqual(shlex.split(command[command.index("-e") + 1]), backend.ssh_options(target))
        self.assertIn(f"worker:/shared/logs/{record['marker']}/", command)

    def test_scnet_attempt_keeps_its_credential_reference_and_separate_cache(self):
        spec = {**self.spec, "channel": "scnet_mcp",
                "target": {"provider": "scnet-chat", "region": "test", "work_dir": "/shared"}}
        caches = set()
        for task_id in ("one", "two"):
            path = task_state_path(self.root, task_id, initialize=True)
            reference = path.parent / "auth.env"
            reference.write_text("SCNET_USER=same\n")
            write(path, {"task_id": task_id, "scnet_env": str(reference)})
            journal = Journal(self.root, task_id, "step", 1)
            record, permitted = journal.submit(spec)
            self.assertTrue(permitted)
            self.assertEqual(record["scnet_env"], str(reference))
            write(path, {"task_id": task_id, "scnet_env": "/other"})
            recovered, permitted = journal.submit(spec)
            self.assertFalse(permitted)
            self.assertEqual(recovered["scnet_env"], str(reference))
            result = subprocess.check_output(
                [sys.executable, "-B", "-c",
                 "from config import get_cache_path; from config_manager import load_config; "
                 "assert load_config()['user'] == 'same'; print(get_cache_path())"],
                cwd=SKILLS / "scnet-chat/scripts", env={**os.environ, "ONESCIENCE_SCNET_ENV": str(reference)},
                text=True,
            )
            caches.add(result.strip())
        self.assertEqual(len(caches), 2)

    def test_deferred_compute_checks_require_the_same_preflight_in_the_launch_receipt(self):
        script = self.work / "run_job.slurm"
        script.write_text("exit 0\n")
        binding = {"environment_mode": "overlay", "site_config_sha256": "site", "environment_sha256": "env"}
        job = {"launch_binding": binding, "channel": "local_slurm", "local_work_dir": str(self.work),
               "target": {"script": script.name}, "preflight_receipt": {"sha256": "preflight"},
               "startup_guard_preflight_sha256": "preflight"}
        launch = {**binding, "template": "overlay/slurm_dcu.sh",
                  "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest()}
        receipt = script.with_suffix(".slurm.launch.json")
        write(receipt, launch)
        with self.assertRaisesRegex(ValueError, "startup guard"):
            verify_launch_script(job)
        write(receipt, {**launch, "startup_guard_preflight_sha256": "another-preflight"})
        with self.assertRaisesRegex(ValueError, "startup guard"):
            verify_launch_script(job)
        write(receipt, {**launch, "startup_guard_preflight_sha256": "preflight"})
        verify_launch_script(job)

    def test_real_local_job_reattaches_and_repeated_submit_is_safe(self):
        (self.work / "run.sh").write_text("printf x >> launches\nsleep 0.2\nprintf data > output\n")
        with concurrent.futures.ThreadPoolExecutor(2) as pool:
            records = list(pool.map(lambda _: self.job.submit(self.spec)[0], range(2)))
        self.assertEqual(records[0]["marker"], records[1]["marker"])
        self.state()
        self.assertIn(resume(self.root)["action"], {"observe", "resume_owner"})
        job = self.wait_for(lambda job: job["sync_status"] == "complete")
        self.assertEqual(job["execution_state"], "succeeded")
        self.assertEqual((self.work / "launches").read_text(), "x")
        recovered = resume(self.root)
        self.assertEqual(recovered["action"], "resume_owner")
        receipt = recovered["execution_result"]
        self.assertEqual(receipt["artifacts"], {"output": str(self.work / "output")})
        self.assertEqual(receipt["result_identity"], "not_a_result")
        self.assertTrue(receipt["result_identity_basis"])
        self.assertEqual(receipt["observation"]["runtime"]["execution_channel"], "local_direct")
        self.assertEqual(receipt["observation"]["missing"], [])
        event = {**self.job.key, "attempt": 2}
        self.assertEqual(resume(self.root, event)["action"], "ignore")
        self.state("done")
        self.assertEqual(resume(self.root)["action"], "ignore")

    def test_round_job_keeps_location_after_active_step_advances(self):
        state_path = self.root / ".onescience/task_state.json"
        state_path.parent.mkdir()
        self.state()
        state = json.loads(state_path.read_text())
        state["active_step"]["round_index"] = 2
        write(state_path, state)
        (self.work / "run.sh").write_text("echo from-round\nprintf data > output\n")
        self.job.submit(self.spec)
        job = self.wait_for(lambda record: record["sync_status"] == "complete")
        directory = self.root / ".onescience/round_2/runtime/task/step/1"
        self.assertEqual(self.job.path, directory / "job.json")
        self.assertTrue((directory / "submission.sh").is_file())
        logs = self.root / "logs/round_2/task/step/1"
        self.assertTrue(any("from-round" in path.read_text() for path in logs.iterdir()))
        self.assertFalse((directory / "logs").exists())
        self.assertEqual(self.job.view(job)["execution_result"]["observation"]["runtime"]["local_log_dir"], str(logs))
        self.assertEqual(resume(self.root)["action"], "resume_owner")
        state["active_step"] = {"step_id": "new-step", "round_index": 3}
        write(state_path, state)
        reopened = Journal(self.root, "task", "step", 1)
        self.assertEqual(reopened.load()["marker"], job["marker"])
        retried = Journal(self.root, "task", "step", 2)
        self.assertEqual(retried.path.parent.parent, directory.parent)

    def test_real_local_cancel_waits_for_exit_receipt(self):
        (self.work / "run.sh").write_text("exec sleep 25\n")
        self.spec["required_artifacts"] = []
        self.job.submit(self.spec)
        try:
            self.wait_for(lambda job: job["execution_state"] == "running")
        finally:
            self.job.cancel()
        job = self.wait_for(lambda job: job["execution_state"] == "cancelled")
        self.assertTrue(job["cancel_requested"])
        self.assertIn(job["exit_code"], {-15, 143})

    def test_partial_preflight_cannot_submit(self):
        self.spec["preflight_status"] = "partial"
        with patch.object(backend, "prepare") as prepare:
            with self.assertRaisesRegex(ValueError, "preflight"):
                self.job.submit(self.spec)
            prepare.assert_not_called()
        self.assertFalse(self.job.path.exists())

    def test_cli_process_can_resume_a_detached_job(self):
        (self.work / "run.sh").write_text("sleep 0.2\nprintf data > output\n")
        request = self.root / "request.json"
        write(request, self.spec)
        script = SKILLS / "onescience-runtime/scripts/job_lifecycle.py"
        arguments = ["--workspace", str(self.root), "--task-id", "task", "--step-id", "step", "--attempt", "1"]
        first = subprocess.check_output([sys.executable, str(script), "submit_only", *arguments,
                                         "--input", str(request)], text=True, timeout=5)
        result = subprocess.check_output([sys.executable, str(script), "wait", *arguments,
                                          "--wait-seconds", "3"], text=True, timeout=5)
        self.assertEqual(json.loads(first)["marker"], json.loads(result)["marker"])
        self.assertEqual(json.loads(result)["execution_result"]["status"], "success")

    def test_attempt_cannot_skip_an_unresolved_submission(self):
        (self.work / "run.sh").write_text("exit 0\n")
        with patch.object(backend, "submit", return_value=None) as submit:
            self.job.submit(self.spec)
            newer = Journal(self.root, "task", "step", 3)
            with self.assertRaisesRegex(ValueError, "unresolved"):
                newer.submit(self.spec)
            submit.assert_called_once()

    def test_lost_slurm_receipt_is_reconciled_without_resubmitting(self):
        self.spec["channel"] = "local_slurm"
        (self.work / "run.sh").write_text("#!/bin/bash\n#SBATCH -p local\nprintf data > output\n")
        scheduler = {"submissions": 0, "done": False, "visible": False}

        def fake_command(target, argv, **kwargs):
            tool = argv[0]
            if tool == "sbatch":
                scheduler["submissions"] += 1
                scheduler["name"] = next(arg.split("=", 1)[1] for arg in argv if arg.startswith("--job-name="))
                self.assertIn("#SBATCH -p local", kwargs["stdin"])
                return None
            if tool == "squeue":
                name = scheduler.get("name", "")
                name = name.ljust(128) if "%i|%T|%128j" in argv else name[:14]
                data = f"123|RUNNING|{name}\n" if scheduler["visible"] and not scheduler["done"] else ""
                return subprocess.CompletedProcess(argv, 0, data)
            if tool == "sacct":
                data = f"123|COMPLETED|0:0|{scheduler['name']}|cpu=16,gres/dcu=8\n" if scheduler["done"] else ""
                return subprocess.CompletedProcess(argv, 0, data)
            if tool == "cat" and argv[-1].endswith("/exit"):
                return subprocess.CompletedProcess(argv, 1, "")
            return real_command(target, argv, **kwargs)

        real_command = backend.command
        with patch.object(backend, "command", side_effect=fake_command):
            initial, _ = self.job.submit(self.spec)
            self.assertEqual(initial["submission_state"], "unknown")
            scheduler["visible"] = True
            recovered, _ = self.job.submit(self.spec)
            self.assertEqual(scheduler["submissions"], 1)
            self.assertEqual(recovered["identity"]["job_id"], "123")
            self.assertEqual(recovered["execution_state"], "running")
            scheduler["done"] = True
            job, _ = self.job.observe()
            self.assertEqual(job["execution_state"], "succeeded")
            self.assertEqual(job["allocated_tres"], {"cpu": "16", "gres/dcu": "8"})
            self.assertEqual(self.job.view(job)["execution_result"]["status"], "partial")
            (self.work / "output").write_text("collected")
            job, _ = self.job.observe()
            self.assertEqual(self.job.view(job)["execution_result"]["status"], "success")

    def test_scnet_requires_original_provider_and_explicit_artifact_collection(self):
        self.spec.update(channel="scnet_mcp", target={
            "work_dir": "/work/task", "provider": "mcp", "region": "test",
        })
        job, permitted = self.job.submit(self.spec)
        self.assertTrue(permitted)
        self.assertFalse(self.job.submit(self.spec)[1])
        receipt = {
            "target": job["target"], "marker": job["marker"], "source": "mcp",
            "identity": {"platform_task_id": "P1"}, "execution_state": "succeeded", "exit_code": 0,
        }
        with self.assertRaises(ValueError):
            self.job.record({**receipt, "source": "scnet-chat"})
        job, _ = self.job.record(receipt)
        self.assertEqual(job["sync_status"], "partial")
        (self.work / "output").write_text("downloaded")
        job, _ = self.job.record({**receipt, "synced_artifacts": ["output"]})
        self.assertEqual(job["sync_status"], "complete")
        job, _ = self.job.record({**receipt, "execution_state": "running"})
        self.assertEqual(job["execution_state"], "succeeded")
        self.state()
        ref = self.job.view(job)["execution_result"]["observation"]["job_record_path"]
        event = {**self.job.key, "job_record_path": ref, "identity": receipt["identity"]}
        self.assertEqual(resume(self.root, event)["action"], "resume_owner")
        self.assertEqual(resume(self.root, {**event, "identity": {}})["action"], "ignore")

    def test_mcp_slurm_identity_survives_restart_cancel_and_collection(self):
        self.spec.update(channel="scnet_mcp", target={
            "work_dir": "/work/task", "provider": "mcp", "region": "test", "cluster": "alpha",
        })
        job, permitted = self.job.submit(self.spec)
        self.assertTrue(permitted)
        receipt = {"target": job["target"], "marker": job["marker"], "source": "mcp",
                   "identity": {"job_id": "12345", "cluster": "alpha"}, "execution_state": "running"}
        self.job.record(receipt)
        recovered = Journal(self.root, "task", "step", 1)
        job, permitted = recovered.submit(self.spec)
        self.assertFalse(permitted)
        self.assertEqual(recovered.view(job)["execution_result"]["observation"]["runtime"]["job_id"], "12345")
        self.assertTrue(recovered.cancel()[1])
        self.assertFalse(recovered.cancel()[1])
        with self.assertRaises(ValueError):
            recovered.record({**receipt, "identity": {"job_id": "999"}})
        (self.work / "output").write_text("downloaded")
        job, _ = recovered.record({**receipt, "execution_state": "succeeded", "exit_code": 0,
                                   "synced_artifacts": ["output"]})
        self.assertEqual(recovered.view(job)["execution_result"]["status"], "success")
        self.state()
        self.assertEqual(resume(self.root)["action"], "resume_owner")

    def test_external_receipts_validate_native_and_platform_ids_by_provider(self):
        from job_lifecycle import external_identity
        target = {"provider": "mcp", "cluster": "alpha"}
        external_identity({"platform_task_id": "P1", "job_id": "123", "cluster": "alpha"}, target)
        for identity in ({"job_id": ""}, {"job_id": True}, {"job_id": "123;other"},
                         {"job_id": "123", "cluster": "other"}, {"cluster": "alpha"}, {}):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                external_identity(identity, target)
        with self.assertRaises(ValueError):
            external_identity({"job_id": "123"}, {"provider": "scnet-chat"})

    def test_pending_capacity_cannot_submit_without_an_attached_guard(self):
        result = {"status": "resolved", "pending_checks": ["target_device_memory_unverified"],
                  "job_cluster": {"nodes": 1, "gpus_per_node": 1, "gpu_type": "gpu:a100", "partition": "gpu"},
                  "device_memory_gib": 40}
        resolution = self.work / "resources.json"
        write(resolution, result)
        (self.work / "run.sh").write_text("#!/bin/bash\n# onescience:training-entry\nexit 0\n")
        self.spec["resource_resolution_path"] = "work/resources.json"
        with patch.object(backend, "submit") as submit:
            with self.assertRaises((OSError, ValueError)):
                self.job.submit(self.spec)
            submit.assert_not_called()
        self.spec.update(channel="scnet_mcp", target={"work_dir": "/work/task", "provider": "mcp", "region": "test", "script": "run.sh"})
        with self.assertRaises((OSError, ValueError)):
            self.job.submit(self.spec)
        self.assertFalse(self.job.path.exists())

    def test_attached_guard_is_verified_and_fingerprinted_before_mcp_reservation(self):
        import job_resource_guard as guard
        result = {"status": "resolved", "pending_checks": ["target_device_memory_unverified"],
                  "job_cluster": {"nodes": 1, "gpus_per_node": 1, "gpu_type": "gpu:a100", "partition": "gpu"},
                  "device_memory_gib": 40}
        write(self.work / "resources.json", result)
        script = self.work / "run_job.slurm"
        script.write_text("#!/bin/bash\n" + guard.MARKER + "\nexit 0\n")
        guard.attach(script, result)
        self.spec.update(channel="scnet_mcp", resource_resolution_path="work/resources.json",
                         target={"work_dir": "/work/task", "provider": "mcp", "region": "test"})
        job, permitted = self.job.submit(self.spec)
        self.assertTrue(permitted)
        self.assertEqual(set(job["resource_guard_hashes"]), {"script", "config", "guard"})
        script.write_text(script.read_text().replace(" || exit $?", ""))
        with self.assertRaises(ValueError):
            self.job.submit(self.spec)
        # The reserved attempt remains observable without changing its identity or resubmitting.
        self.assertEqual(self.job.observe()[0]["submission_state"], "submitting")

import io
import json
import os
import sys
import tarfile
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import fetch_resource as fetch


class TrainingProvisionTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.shared = self.root / "onedatasets"
        self.models = self.root / "onemodels"
        for path in (self.shared, self.models):
            path.mkdir()
        self.task = self.root / "task"
        self.task.mkdir()
        shared_roots = patch.dict(fetch.rp.SHARED_ROOTS, dataset=self.shared, model=self.models)
        shared_roots.start()
        self.addCleanup(shared_roots.stop)

    def args(self, *options):
        parser = fetch.argparse.ArgumentParser()
        fetch._add_common(parser)
        fetch._add_provision(parser)
        return parser.parse_args(["--name", "training-input", "--kind", "dataset",
                                  "--task-run-dir", str(self.task), *options])

    def write_file(self, path):
        destination = self.shared / path
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(b"test fixture")
        return destination

    def test_known_repo_name_is_used_before_network(self):
        needed = self.write_file("provider/Repository_Name/subset/part.bin")
        args = self.args("--repo-id", "provider/repository-name", "--required-file", "subset/part.bin")
        with patch.object(fetch, "_stage3_plan") as plan:
            result = fetch.provision_one("training-input", "dataset", args)
        plan.assert_not_called()
        self.assertEqual(result["path"], str(needed.parents[1]))
        self.assertEqual(result["local_match"]["matched_name"], "provider/repository-name")

    def test_documented_path_beats_single_names_and_environment_roots(self):
        needed = self.write_file("ShockCast/Circular-Blast/plt_2.h5")
        self.write_file("circular-blast/plt_2.h5")
        args = self.args("--local-alias", "shockcast", "--local-alias", "circular-blast",
                         "--local-alias", "ShockCast/Circular-Blast",
                         "--required-file", "plt_*.h5")
        with patch.dict(os.environ, {"ONESCIENCE_DATASETS_DIR": str(self.models)}), \
             patch.object(fetch, "_stage3_plan") as plan:
            result = fetch.provision_one("shockcast-circular-blast", "dataset", args)
        plan.assert_not_called()
        self.assertEqual(result["local_path"], str(needed.parent))
        self.assertEqual(result["local_match"]["matched_name"], "ShockCast/Circular-Blast")
        self.assertEqual(list(self.task.iterdir()), [])

    def test_resolved_online_name_triggers_second_local_lookup(self):
        needed = self.write_file("DownloadRepo/part.bin")
        args = self.args("--required-file", "part.bin")
        step = {"repo_id": "provider/DownloadRepo", "repo_id_source": fetch.SOURCE_SEARCH_RANKED,
                "selection": {"chosen": "provider/DownloadRepo"}}
        with patch.object(fetch, "_stage3_plan", return_value=[step]), \
             patch.object(fetch, "_stage3_fetch") as download:
            result = fetch.provision_one("training-input", "dataset", args)
        download.assert_not_called()
        self.assertEqual(result["path"], str(needed.parent))
        self.assertIsNone(result["fetch_attempts"])

    def test_download_filename_matches_standalone_file(self):
        needed = self.write_file("saved/actual-input.bin")
        args = self.args("--download-file", "actual-input.bin", "--required-file", "actual-input.bin")
        with patch.object(fetch, "_stage3_plan") as plan:
            result = fetch.provision_one("training-input", "dataset", args)
        plan.assert_not_called()
        self.assertEqual(result["path"], str(needed))

    def test_opaque_url_filename_metadata_enables_local_reuse(self):
        needed = self.write_file("saved/actual-input.bin")
        args = self.args("--source", "url", "--source-url", "https://example.test/download/42",
                         "--required-file", "actual-input.bin")
        with patch.object(fetch.hub, "url_download_name", return_value=needed.name) as metadata, \
             patch.object(fetch, "_stage3_fetch") as download:
            result = fetch.provision_one("training-input", "dataset", args)
        metadata.assert_called_once()
        download.assert_not_called()
        self.assertEqual(result["path"], str(needed))

    def test_direct_download_uses_explicit_filename_to_unpack_opaque_url(self):
        raw = io.BytesIO()
        with tarfile.open(fileobj=raw, mode="w:gz") as archive:
            member = tarfile.TarInfo("Weights.bin")
            member.size = 3
            archive.addfile(member, io.BytesIO(b"abc"))
        raw.seek(0)
        with patch.object(fetch.hub.urllib.request, "urlopen", return_value=raw):
            fetch.hub._via_url("https://example.test/download/42", self.task, "input", 4096,
                               download_name="package.tar.gz")
        self.assertEqual((self.task / "Weights.bin").read_bytes(), b"abc")
        self.assertEqual(sorted(path.name for path in self.task.iterdir()), ["Weights.bin"])

    def test_archive_is_probed_without_writes_then_staged_and_reused(self):
        archive = self.models / "downloaded.tar.gz"
        with tarfile.open(archive, "w:gz") as output:
            member = tarfile.TarInfo("package/weights/w.pt")
            member.size = 3
            output.addfile(member, io.BytesIO(b"abc"))
        options = ("--download-name", archive.name, "--required-file", "weights/w.pt")
        with patch.object(fetch, "_stage3_plan") as plan:
            result = fetch.provision_one("training-input", "model", self.args(*options, "--probe-only"))
            self.assertTrue(result["materialization_required"])
            self.assertEqual(list(self.task.iterdir()), [])
            result = fetch.provision_one("training-input", "model", self.args(*options))
            with patch.object(fetch.hub, "_extract_archive", side_effect=AssertionError("archive already staged")):
                fetch.provision_one("training-input", "model", self.args(*options))
        plan.assert_not_called()
        self.assertFalse(result["materialization_required"])
        self.assertEqual(Path(result["path"]), self.task / "training-input")
        self.assertEqual((Path(result["path"]) / "weights/w.pt").read_bytes(), b"abc")
        self.assertTrue(archive.is_file())

        native = self.root / "native-assets"
        with patch.object(fetch, "_stage3_plan") as plan:
            args = self.args(*options, "--task-resource-dir", str(native))
            result = fetch.provision_one("training-input", "model", args)
        plan.assert_not_called()
        self.assertEqual(Path(result["path"]), native / "training-input")

    def test_sources_and_revision_disambiguate_shared_candidates(self):
        self.write_file("alias-one/part.bin")
        winner = self.write_file("alias-two/part.bin").parent
        args = self.args("--local-alias", "alias-one", "--local-alias", "alias-two",
                         "--required-file", "part.bin", "--repo-id", "site/known")
        with patch.object(fetch, "_stage3_plan") as plan:
            with self.assertRaises(fetch.Blocked) as outcome:
                fetch.provision_one("training-input", "dataset", args)
            self.assertEqual(outcome.exception.reason, "shared_resource_ambiguous")
            (winner / fetch.TASK_RECEIPT).write_text(json.dumps({"repo_id": "site/known", "revision": "v2"}))
            args.revision = "v2"
            result = fetch.provision_one("training-input", "dataset", args)
        plan.assert_not_called()
        self.assertEqual(result["path"], str(winner))

    def test_missing_candidates_download_and_reuse_each_resource_at_task_root(self):
        args = self.args("--local-alias", "missing-alias", "--repo-id", "provider/remote")
        observed = []
        original = fetch.task_local

        def probe(*args, **kwargs):
            observed.append("probe")
            return original(*args, **kwargs)

        def backend(name, kind, path, step, args, work):
            observed.append("download")
            path.mkdir()
            (path / "part.bin").write_bytes(b"test fixture")
            return fetch.hub.FetchResult(repo_id=step["repo_id"], repo_type=kind,
                                         local_path=str(path), method="sdk", files=1, bytes=12,
                                         repo_id_source=step["repo_id_source"], warnings=[])

        with patch.object(fetch, "task_local", side_effect=probe), \
             patch.object(fetch.rp, "free_bytes", return_value=None), \
             patch.object(fetch, "_stage3_fetch", side_effect=backend):
            for name, kind in (("shockcast-circular-blast", "dataset"),
                               ("OneScience_ShockCast", "model"),
                               ("ShockCast-CircularBlast-CFL", "model")):
                with self.subTest(name=name):
                    observed.clear()
                    result = fetch.provision_one(name, kind, args)
                    self.assertEqual(observed, ["probe", "download"])
                    self.assertEqual(result["resolution_method"], "modelscope_fetch")
                    self.assertEqual(result["local_path"], str(self.task / name))
                    result = fetch.provision_one(name, kind, args)
                    self.assertEqual(observed, ["probe", "download", "probe"])
                    self.assertEqual(result["resolution_method"], "cache_hit")

    def test_previous_default_task_directory_is_reused(self):
        args = self.args("--repo-id", "provider/remote", "--task-resource-dir", "data/raw")
        previous = self.task / "data/raw/training-input"
        previous.mkdir(parents=True)
        (previous / "part.bin").write_bytes(b"test fixture")
        (previous / fetch.TASK_RECEIPT).write_text(json.dumps({
            "repo_id": "provider/remote", "source": "modelscope",
            "content_digest": fetch.rp.content_digest(previous),
        }))
        args.task_resource_dir = None
        with patch.object(fetch, "_stage3_plan") as plan:
            result = fetch.provision_one("training-input", "dataset", args)
        plan.assert_not_called()
        self.assertEqual(result["local_path"], str(previous))

    def test_publish_preserves_unmanaged_task_directory(self):
        destination = self.task / "config"
        destination.mkdir()
        existing = destination / "train.yaml"
        existing.write_text("epochs: 10")
        payload = self.root / "payload"
        payload.mkdir()

        with self.assertRaises(fetch.Blocked) as error:
            fetch.publish_task_resource(payload, destination, self.root)

        self.assertEqual(error.exception.reason, "verification_failed")
        self.assertEqual(existing.read_text(), "epochs: 10")


if __name__ == "__main__":
    unittest.main()

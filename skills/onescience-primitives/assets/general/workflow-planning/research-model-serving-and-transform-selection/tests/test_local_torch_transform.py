import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path


class LocalTorchTransformTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import torch
        except ImportError as exc:
            raise unittest.SkipTest(str(exc)) from exc
        cls.torch = torch
        path = Path(__file__).resolve().parents[1] / "scripts/local_torch_transform.py"
        spec = importlib.util.spec_from_file_location(path.stem, path)
        cls.converter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.converter)

    def test_quantization_and_merge_load_and_regress(self):
        torch = self.torch
        model = torch.nn.Sequential(torch.nn.Linear(2, 1)).eval()
        with torch.no_grad():
            model[0].weight.fill_(0.5)
            model[0].bias.zero_()
        args = (torch.ones(2, 2),)
        peer = {"0.weight": torch.full((1, 2), 0.6), "0.bias": torch.zeros(1)}
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            quantized = self.converter.execute(model, args, root / "int8", 0.05)
            merged = self.converter.execute(model, args, root / "merged", 0.15, peer_state=peer)
            self.assertEqual(quantized["reload_error"], 0)
            self.assertAlmostEqual(merged["source_max_abs_error"], 0.1, places=6)
            for manifest in (quantized, merged):
                artifact = Path(manifest["artifact"])
                self.assertEqual(hashlib.sha256(artifact.read_bytes()).hexdigest(), manifest["sha256"])
            with self.assertRaisesRegex(ValueError, "exceeds"):
                self.converter.execute(model, args, root / "reject", 0.05, peer_state=peer)
            self.assertFalse((root / "reject").exists())

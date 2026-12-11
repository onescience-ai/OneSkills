import hashlib
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
RUNTIME_SCRIPTS = next(parent / "onescience-runtime/scripts" for parent in Path(__file__).resolve().parents
                       if (parent / "onescience-runtime/scripts/local_model_handoff.py").is_file())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class LocalActivationPatchTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            import torch
        except ImportError as exc:
            raise unittest.SkipTest(str(exc)) from exc
        cls.torch = torch
        path = SCRIPTS / "local_activation_patch.py"
        spec = importlib.util.spec_from_file_location(path.stem, path)
        cls.interpreter = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.interpreter)

    def test_patch_with_control(self):
        torch = self.torch
        model = torch.nn.Sequential(torch.nn.Linear(2, 2), torch.nn.ReLU(), torch.nn.Linear(2, 1)).eval()
        with torch.no_grad():
            model[0].weight.copy_(torch.eye(2))
            model[0].bias.zero_()
            model[2].weight.fill_(1)
            model[2].bias.zero_()
        local = self.interpreter.patch(model, "1", (torch.ones(1, 2),), (torch.full((1, 2), 2.0),))
        self.assertEqual(local["baseline"].item(), 2)
        self.assertEqual(local["control"].item(), 2)
        self.assertEqual(local["intervention"].item(), 4)
        self.assertFalse(model[1]._forward_hooks)

    def test_cpu_step_validates_handoff_and_returns_hashed_outputs(self):
        torch = self.torch
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            materialized = root / "tool/scripts"
            materialized.mkdir(parents=True)
            for name in ("run_step.py", "local_activation_patch.py"):
                shutil.copy2(SCRIPTS / name, materialized / name)
            factory = root / "factory.py"
            factory.write_text("import torch\n\nclass ProjectModel(torch.nn.Module):\n"
                               "    def __init__(self):\n        super().__init__()\n"
                               "        self.linear = torch.nn.Linear(2, 1)\n"
                               "    def forward(self, features):\n        return self.linear(features)\n\n"
                               "def build_model():\n    return ProjectModel()\n", encoding="utf-8")
            torch.save({"linear.weight": torch.full((1, 2), 0.5), "linear.bias": torch.zeros(1)}, root / "weights.pt")
            torch.save((torch.ones(1, 2),), root / "inputs.pt")
            torch.save((torch.full((1, 2), 2.0),), root / "donor.pt")
            (root / "products").mkdir()

            def ref(name):
                return {"path": name, "sha256": digest(root / name)}

            def invoke(inputs, approved=True):
                handoff = root / "handoff.yaml"
                step = {"execution_skill": "onescience-runtime", "attempt": 2, "output_root": "products",
                        "execution_flags": {"training_allowed": False}, "inputs": inputs}
                handoff.write_text(json.dumps({"step_handoff": step}), encoding="utf-8")
                command = [sys.executable, "-B", str(materialized / "run_step.py"),
                           "--runtime-scripts", str(RUNTIME_SCRIPTS),
                           "--workspace", temporary, "--handoff", str(handoff)]
                if approved:
                    command.extend(("--trusted-factory", str(factory)))
                done = subprocess.run(command, check=True, capture_output=True, text=True)
                result = json.loads(done.stdout)["execution_result"]
                self.assertEqual(result["attempt"], 2)
                self.assertEqual(result["result_identity"], "not_a_result")
                for output in result["artifacts"]:
                    self.assertEqual(digest(Path(output["path"])), output["sha256"])
                return result

            model = {"factory": ref("factory.py"), "checkpoint": ref("weights.pt")}
            intervention = {"approved_model": model, "approved_inputs": {"baseline": ref("inputs.pt"), "donor": ref("donor.pt")},
                            "intervention_spec": {"target_layer": "linear"}, "output_dir": "products/intervention"}
            self.assertEqual(invoke(intervention, approved=False)["status"], "blocked")
            self.assertFalse((root / intervention["output_dir"]).exists())
            self.assertEqual(invoke(intervention)["status"], "success")
            manifest = json.loads((root / "products/intervention/intervention_manifest.json").read_text(encoding="utf-8"))
            self.assertEqual(manifest["response_summary"]["max_abs_difference"], 1.0)

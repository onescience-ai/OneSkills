"""Bind a trusted CPU project model to a no-training executor step."""

import argparse
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path
import pickle
import sys
import tempfile
from types import ModuleType

from job_lifecycle import scoped


class MissingRunner(ValueError):
    pass


def stream_digest(stream):
    hasher = hashlib.sha256()
    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
        hasher.update(chunk)
    return hasher.hexdigest()


@contextmanager
def verified(root, reference):
    path = scoped(root, reference["path"])
    with path.open("rb") as stream:
        if stream_digest(stream) != reference["sha256"]:
            raise ValueError(f"input fingerprint mismatch: {path.name}")
        stream.seek(0)
        yield stream


def load_weights(root, reference):
    import torch

    with verified(root, reference) as stream:
        return torch.load(stream, map_location="cpu", weights_only=True)


def tensor_args(root, reference):
    import torch

    args = load_weights(root, reference)
    if (not isinstance(args, (list, tuple)) or not args
            or any(not isinstance(arg, torch.Tensor) or not arg.numel() or not torch.isfinite(arg).all() for arg in args)):
        raise ValueError("runner input must contain finite CPU tensors as positional arguments")
    return tuple(args)


def model_for(root, reference, trusted_factory):
    import torch

    factory_ref = reference["factory"]
    path = scoped(root, factory_ref["path"])
    if trusted_factory is None or scoped(root, trusted_factory) != path:
        raise MissingRunner("no explicitly approved local model factory matches the handoff")
    with verified(root, factory_ref) as stream:
        source = stream.read()
        if hashlib.sha256(source).hexdigest() != factory_ref["sha256"]:
            raise ValueError("factory changed after fingerprint validation")
    name = f"oneskills_approved_model_{factory_ref['sha256']}"
    module = ModuleType(name)
    module.__file__ = str(path)
    sys.modules[name] = module
    exec(compile(source, str(path), "exec"), vars(module))
    factory = getattr(module, "build_model", None)
    if not callable(factory):
        raise MissingRunner("factory must provide build_model()")
    with torch.no_grad():
        model = factory()
        if not isinstance(model, torch.nn.Module) or any(
            tensor.device.type != "cpu" for tensor in (*model.parameters(), *model.buffers())
        ):
            raise MissingRunner("factory must build an eager CPU torch.nn.Module")
        model.load_state_dict(load_weights(root, reference["checkpoint"]), strict=True)
        return model.eval()


def result(step, status, detail, artifacts=None, failure=None):
    outputs = artifacts or []
    return {"execution_result": {
        "skill": step["execution_skill"], "attempt": step["attempt"], "status": status,
        "failure_category": failure, "result_identity": "not_a_result",
        "result_identity_basis": "No-training technical execution, not an independent scientific validation",
        "artifacts": outputs, "events": [], "observation": {
            "summary": detail, "completed": [item["path"] for item in outputs],
            "missing": [] if status == "success" else step.get("required_outputs", []),
            "risks": [] if status == "success" else [detail], "next_recommendation": None,
        },
    }}


def run(root, step, owner, model_key, manifest_name, operation, trusted_factory=None):
    if step.get("execution_skill") != owner or type(step.get("attempt")) is not int or step["attempt"] < 1:
        raise ValueError("handoff owner or attempt is invalid")
    try:
        inputs = step["inputs"]
        output_root = scoped(root, step["output_root"])
        destination = scoped(root, inputs["output_dir"])
        if destination == output_root or not destination.is_relative_to(output_root) or destination.exists():
            raise ValueError("step output must be a new directory within its authorized output root")
        model = model_for(root, inputs[model_key], trusted_factory)
        with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
            staging = Path(temporary) / "artifacts"
            manifest = operation(root, inputs, model, staging)
            if "artifact" in manifest:
                manifest["artifact"] = Path(manifest["artifact"]).name
            (staging / manifest_name).write_text(json.dumps(manifest, ensure_ascii=False, indent=2, allow_nan=False) + "\n",
                                                encoding="utf-8")
            artifacts = []
            for path in sorted(staging.iterdir()):
                with path.open("rb") as stream:
                    artifacts.append({"path": str(destination / path.name), "sha256": stream_digest(stream)})
            destination.mkdir()
            for path in staging.iterdir():
                path.replace(destination / path.name)
        return result(step, "success", "CPU operation and technical checks completed", artifacts)
    except (MissingRunner, ImportError) as error:
        return result(step, "blocked", str(error), failure="dependency")
    except (OSError, KeyError, ValueError, RuntimeError, TypeError, AttributeError, IndexError,
            pickle.UnpicklingError, EOFError, SyntaxError) as error:
        return result(step, "failed", str(error), failure="data")


def main(owner, model_key, manifest_name, operation):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "onescience-orchestrator/scripts"))
    from prepare_step_context import read_document

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--handoff", type=Path, required=True)
    parser.add_argument("--trusted-factory", type=Path)
    args = parser.parse_args()
    try:
        root = args.workspace.resolve(strict=True)
        step = read_document(scoped(root, args.handoff))["step_handoff"]
        print(json.dumps(run(root, step, owner, model_key, manifest_name, operation, args.trusted_factory),
                         ensure_ascii=False, allow_nan=False))
    except (OSError, KeyError, ValueError, TypeError) as error:
        parser.exit(2, f"invalid local model handoff: {error}\n")

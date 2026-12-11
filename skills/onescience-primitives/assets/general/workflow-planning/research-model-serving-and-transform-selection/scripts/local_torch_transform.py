"""Check and save a narrow transformation of a trusted local PyTorch model."""

import copy
import hashlib
import math
import tempfile
from pathlib import Path

import torch


def comparison(reference, actual, tolerance):
    if (not isinstance(reference, torch.Tensor) or not isinstance(actual, torch.Tensor)
            or reference.shape != actual.shape or not reference.numel()
            or not torch.isfinite(reference).all() or not torch.isfinite(actual).all()):
        raise ValueError("regression requires finite and shape-compatible tensor outputs")
    error = (reference.double() - actual.double()).abs().max().item()
    if not math.isfinite(error) or error > tolerance:
        raise ValueError(f"regression error {error} exceeds {tolerance}")
    return error


def merge_state(model, peer):
    source = model.state_dict()
    parameter_names = set(dict(model.named_parameters(remove_duplicate=False)))
    if source.keys() != peer.keys():
        raise ValueError("state dict keys do not match")
    merged = {}
    for name, tensor in source.items():
        other = peer[name]
        if (not isinstance(tensor, torch.Tensor) or not isinstance(other, torch.Tensor)
                or tensor.shape != other.shape or tensor.dtype != other.dtype
                or other.device.type != "cpu" or not torch.isfinite(tensor).all() or not torch.isfinite(other).all()):
            raise ValueError(f"incompatible state entry: {name}")
        if name in parameter_names and tensor.is_floating_point():
            merged[name] = tensor * 0.5 + other * 0.5
        elif torch.equal(tensor, other):
            merged[name] = tensor.clone()
        else:
            raise ValueError(f"cannot combine differing non-floating parameters or buffers: {name}")
    return merged


def execute(model, run_args, output_dir, tolerance, peer_state=None):
    if tolerance < 0 or not math.isfinite(tolerance):
        raise ValueError("regression tolerance must be finite and nonnegative")
    if (any(layer.training for layer in model.modules())
            or any(tensor.device.type != "cpu" for tensor in (*model.parameters(), *model.buffers()))):
        raise ValueError("expected a CPU model in eval mode")
    result_dir = Path(output_dir)
    with tempfile.TemporaryDirectory(dir=result_dir.parent) as temporary, torch.no_grad():
        reference = model(*run_args)
        transformed = copy.deepcopy(model)
        if peer_state is None:
            operation = "cpu_dynamic_int8_linear_torchscript"
            transformed = torch.ao.quantization.quantize_dynamic(transformed, {torch.nn.Linear}, dtype=torch.qint8)
            if not any(isinstance(layer, torch.ao.nn.quantized.dynamic.Linear) for layer in transformed.modules()):
                raise ValueError("no eligible child Linear layer was converted")
            staged = Path(temporary) / "model.ts"
            torch.jit.script(transformed).save(str(staged))
            reloaded = torch.jit.load(str(staged), map_location="cpu").eval()
        else:
            operation = "cpu_same_base_state_average"
            transformed.load_state_dict(merge_state(model, peer_state), strict=True)
            staged = Path(temporary) / "state.pt"
            torch.save(transformed.state_dict(), staged)
            reloaded = copy.deepcopy(model)
            reloaded.load_state_dict(torch.load(staged, weights_only=True, map_location="cpu"), strict=True)
        expected = transformed(*run_args)
        measured = reloaded(*run_args)
        reload_error = comparison(expected, measured, 0)
        source_error = comparison(reference, measured, tolerance)
        result_dir.mkdir()
        final_path = result_dir / staged.name
        staged.replace(final_path)
        with final_path.open("rb") as stream:
            digest = hashlib.sha256()
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                digest.update(chunk)
    return {"operation": operation, "artifact": str(final_path), "sha256": digest.hexdigest(),
            "torch_version": str(torch.__version__), "reload_error": reload_error,
            "source_max_abs_error": source_error, "tolerance": tolerance}

"""Local eager-mode intervention on one explicitly authorized PyTorch layer."""

import torch


def check_tensor(tensor):
    if not isinstance(tensor, torch.Tensor) or tensor.numel() == 0 or not torch.isfinite(tensor).all():
        raise ValueError("expected nonempty finite Tensor activation and model output")


def patch(model, target, inputs, donor_inputs):
    if any(layer.training for layer in model.modules()):
        raise ValueError("all model layers must already be in eval mode")
    if not target:
        raise ValueError("target a named child layer")
    layer = model.get_submodule(target)

    def run(arguments, replacement=None):
        observed = []

        def hook(_layer, _arguments, output):
            check_tensor(output)
            observed.append(output.detach().clone())
            if replacement is not None:
                if (output.shape, output.dtype, output.device) != (replacement.shape, replacement.dtype, replacement.device):
                    raise ValueError("unaligned activation shape, dtype or device")
                return replacement.clone()
            return None

        handle = layer.register_forward_hook(hook)
        try:
            with torch.no_grad():
                response = model(*arguments)
                check_tensor(response)
                response = response.detach().clone()
        finally:
            handle.remove()
        if len(observed) != 1:
            raise ValueError("target must be invoked exactly once per forward")
        return response, observed[0]

    baseline, target_activation = run(inputs)
    _, source_activation = run(donor_inputs)
    control, _ = run(inputs, target_activation)
    if not torch.equal(control, baseline):
        raise ValueError("self-patch control did not recover baseline")
    intervention, _ = run(inputs, source_activation)
    if intervention.shape != baseline.shape or intervention.dtype != baseline.dtype:
        raise ValueError("intervention changed output interface")

    def summarize(activation):
        return {"shape": list(activation.shape), "dtype": str(activation.dtype),
                "mean_abs": activation.double().abs().mean().item()}

    return {"target": target, "torch_version": str(torch.__version__), "self_patch_ok": True,
            "target_activation": summarize(target_activation), "source_activation": summarize(source_activation),
            "baseline": baseline, "control": control, "intervention": intervention}

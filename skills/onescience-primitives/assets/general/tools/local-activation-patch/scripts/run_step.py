"""Run an explicit activation tool action owned by Runtime, never a separate skill."""

import argparse
from pathlib import Path
import sys

# The helper belongs to the installed Runtime. Explicit location also supports
# materializing these two tool assets into a project directory.
bootstrap = argparse.ArgumentParser(add_help=False)
bootstrap.add_argument("--runtime-scripts", type=Path, required=True)
support, remaining = bootstrap.parse_known_args()
runtime_scripts = support.runtime_scripts.resolve(strict=True)
if not all((runtime_scripts / name).is_file() for name in ("local_model_handoff.py", "job_lifecycle.py")):
    bootstrap.error("--runtime-scripts must name the installed Runtime scripts directory")
sys.path.insert(0, str(runtime_scripts))
sys.argv = [sys.argv[0], *remaining]
from local_model_handoff import main, tensor_args


def operation(root, inputs, model, staging):
    from local_activation_patch import patch

    spec = inputs["intervention_spec"]
    approved = inputs["approved_inputs"]
    baseline = tensor_args(root, approved["baseline"])
    donor = tensor_args(root, approved["donor"])
    if len(baseline) != len(donor) or any(left.shape != right.shape or left.dtype != right.dtype
                                         for left, right in zip(baseline, donor)):
        raise ValueError("baseline and donor tensor interfaces must match")
    response = patch(model, spec["target_layer"], baseline, donor)
    reference = response.pop("baseline")
    response.pop("control")
    intervention = response.pop("intervention")
    delta = (intervention.double() - reference.double()).abs()
    if not delta.isfinite().all():
        raise ValueError("nonfinite intervention response difference")
    staging.mkdir()
    return {**response, "model": inputs["approved_model"], "inputs": approved,
            "response_summary": {"max_abs_difference": delta.max().item(),
                                 "mean_abs_difference": delta.mean().item(), "shape": list(reference.shape)},
            "scope": "one target layer and the provided paired inputs; no causal or generalization claim"}


if __name__ == "__main__":
    main("onescience-runtime", "approved_model", "intervention_manifest.json", operation)

"""Attach and run a device-capacity guard before a rendered Slurm training entry."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shlex
import shutil
import socket
import sys


MARKER = "# onescience:training-entry"
BEGIN = "# onescience:resource-guard:begin"
END = "# onescience:resource-guard:end"
SIDECAR = ".onescience_resource_guard.py"
CONFIG = ".onescience_resource_guard.json"


def accelerator_family(gpu_type):
    family, _, model = gpu_type.partition(":")
    if family == "dcu" or re.match(r"hygon|dcu|amd|mi[123]\d\d|[kz]100|rocm", model, re.I):
        return "dcu"
    return family


def requirements(result):
    if result.get("status") != "resolved":
        raise ValueError("resolve job resource conflicts and missing fields before attaching a guard")
    pending = result.get("pending_checks", [])
    if not isinstance(pending, list) or set(pending) - {"target_device_memory_unverified"}:
        raise ValueError("only target device capacity may be deferred to this guard")
    if not pending:
        return None
    cluster = result["job_cluster"]
    count, nodes, memory = cluster["gpus_per_node"], cluster["nodes"], result["device_memory_gib"]
    if any(type(value) is not int or value < 1 for value in (count, nodes)):
        raise ValueError("the device guard requires positive node and device counts")
    if isinstance(memory, bool) or not isinstance(memory, (int, float)) or not math.isfinite(memory) or memory <= 0:
        raise ValueError("the device guard requires a finite positive memory demand")
    return {"gpus_per_node": count, "nodes": nodes, "device_memory_gib": memory,
            "gpu_type": cluster["gpu_type"], "partition": cluster["partition"]}


def attach(script, result, python="python"):
    required = requirements(result)
    text = script.read_text()
    if text.count(BEGIN) or text.count(END):
        if text.count(BEGIN) != 1 or text.count(END) != 1:
            raise ValueError("ambiguous resource guard block")
        start, finish = text.index(BEGIN), text.index(END) + len(END)
        if finish < start:
            raise ValueError("invalid resource guard block")
        text = text[:start] + text[finish:].lstrip("\n")
    if required is None:
        script.write_text(text)
        return {"guard_required": False, "sidecars": []}
    if text.count(MARKER) != 1:
        raise ValueError("the rendered template must contain exactly one training-entry marker")
    source = Path(__file__).resolve()
    dest = script.parent / SIDECAR
    shutil.copyfile(source, dest)
    config = script.parent / CONFIG
    required["python"] = python
    config.write_text(json.dumps(required, indent=2) + "\n")
    block = guard_block(required)
    script.write_text(text.replace(MARKER, block + MARKER, 1))
    return {"guard_required": True, "sidecars": [SIDECAR, CONFIG],
            "guard_sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
            "config_sha256": hashlib.sha256(config.read_bytes()).hexdigest(),
            "script_sha256": hashlib.sha256(script.read_bytes()).hexdigest()}


def guard_block(required):
    argv = [required["python"], SIDECAR, "check", "--input", CONFIG]
    if required["nodes"] > 1:
        argv = ["srun", "--nodes=" + str(required["nodes"]), "--ntasks=" + str(required["nodes"]),
                "--ntasks-per-node=1", "--kill-on-bad-exit=1", *argv]
    return BEGIN + "\n" + shlex.join(argv) + " || exit $?\n" + END + "\n"


def verify_attachment(script, result):
    required = requirements(result)
    if required is None:
        return None
    config, source = script.parent / CONFIG, script.parent / SIDECAR
    saved = json.loads(config.read_text())
    if {key: value for key, value in saved.items() if key != "python"} != required:
        raise ValueError("resource guard configuration differs from the resolved demand")
    if not isinstance(saved.get("python"), str) or not saved["python"].strip():
        raise ValueError("resource guard interpreter is missing")
    text = script.read_text()
    block = guard_block(saved)
    if text.count(block) != 1 or text.count(MARKER) != 1 or text.index(block) > text.index(MARKER):
        raise ValueError("resource guard must run before the training entry")
    if source.read_bytes() != Path(__file__).read_bytes():
        raise ValueError("resource guard source differs from the verified helper")
    return {name: hashlib.sha256(path.read_bytes()).hexdigest()
            for name, path in [("script", script), ("config", config), ("guard", source)]}


def probe_devices():
    # PyTorch uses the same device API for CUDA and HIP; no package is installed here.
    import torch
    if not torch.cuda.is_available():
        raise ValueError("target interpreter cannot access CUDA/HIP devices")
    return {"backend": "hip" if getattr(torch.version, "hip", None) else "cuda",
            "devices": [{"index": index, "free_gib": free / 1024 ** 3,
                         "total_gib": total / 1024 ** 3}
                        for index in range(torch.cuda.device_count())
                        for free, total in [torch.cuda.mem_get_info(index)]]}


def check(required):
    # Validate the sidecar even when invoked independently on a compute node.
    requirements({"status": "resolved", "pending_checks": ["target_device_memory_unverified"],
                  "job_cluster": required, "device_memory_gib": required["device_memory_gib"]})
    inventory = probe_devices()
    count = required["gpus_per_node"]
    devices = inventory["devices"]
    if len(devices) < count:
        raise ValueError("allocated process sees fewer devices than the training topology requires")
    kind = accelerator_family(required["gpu_type"])
    if kind in {"gpu", "dcu"}:
        expected = "hip" if kind == "dcu" else "cuda"
        if inventory["backend"] != expected:
            raise ValueError("target accelerator backend differs from the selected device kind")
    if any(device["free_gib"] < required["device_memory_gib"] for device in devices[:count]):
        raise ValueError("allocated devices have insufficient free memory for this training demand")
    return {"status": "passed", "scope": "target_process", "host": socket.gethostname(),
            "required_device_memory_gib": required["device_memory_gib"], **inventory}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["attach", "check"])
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--script", type=Path)
    parser.add_argument("--python", default="python", help="target environment's Python executable")
    args = parser.parse_args()
    if args.action == "attach" and args.script is None:
        parser.error("attach requires --script")
    try:
        spec = json.loads(args.input.read_text())
        result = attach(args.script, spec, args.python) if args.action == "attach" else check(spec)
    except (ValueError, TypeError, KeyError, OSError, ImportError, RuntimeError, AttributeError) as exc:
        print(json.dumps({"status": "failed", "stage": "resource_guard", "error": str(exc)}), file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

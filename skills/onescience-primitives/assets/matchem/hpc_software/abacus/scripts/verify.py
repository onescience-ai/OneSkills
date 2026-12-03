#!/usr/bin/env python3
"""Dispatch one or both ABACUS basis checks through the bundled Slurm runner."""

import argparse
import pathlib
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=pathlib.Path)
    parser.add_argument("--basis", choices=("pw", "lcao"), help="omit to verify both basis types")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--submit", action="store_true")
    args, extra = parser.parse_known_args()
    if not args.basis and any(flag in extra for flag in ("--case-dir", "--previous-job-id")):
        parser.error("--case-dir and --previous-job-id require a single --basis")
    runner = pathlib.Path(__file__).resolve().with_name("generate.py")
    failed = False
    for basis in ((args.basis,) if args.basis else ("pw", "lcao")):
        print(f"Validating ABACUS {basis.upper()}", flush=True)
        command = (sys.executable, "-B", str(runner), str(args.package), "--app", "abacus", "--basis", basis,
                   "--submit" if args.submit else "--check", *extra)
        if subprocess.run(command, check=False).returncode:
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

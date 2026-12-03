#!/usr/bin/env python3
"""Acquire pinned LCAO test data only if no verified local copy is available."""

import argparse
import hashlib
import os
import pathlib
import re
import subprocess
import tarfile


FILES = {
    "Si.pz-vbc.UPF": "6ab22ac0f3309ea597fc4a0c634d11b9c81e1c3a99d9d504eebee2b79a5d699b",
    "Si_lda_8.0au_50Ry_2s2p1d": "527cd5d942205c424c58b9de113de1aa163319d7c4051961724f281884d1483f",
}
UPSTREAM = "https://raw.githubusercontent.com/deepmodeling/abacus-develop/v3.9.0.27/tests/PP_ORB"
SITE = pathlib.Path("/public/home/hpc_test01/jcl/HPC_APPS/abacus-develop-3.9.0.27/tests/PP_ORB")
LIBRARIES = (
    ("fftw-3.3.10", "https://www.fftw.org/fftw-3.3.10.tar.gz",
     "56c932549852cddcfafdab3820b0200c7742675be92179e59e6215b340e26467",
     ("libfftw3.so.3", "libfftw3_omp.so.3")),
    ("OpenBLAS-0.3.21", "https://github.com/OpenMathLib/OpenBLAS/archive/refs/tags/v0.3.21.tar.gz",
     "f36ba3d7a60e7c8bcc54cd9aaa9b1223dd42eaf02c811791c37e8ca707c241ca",
     ("libopenblas.so.0",)),
)


def verified(directory):
    return all((directory / name).is_file() and
               hashlib.sha256((directory / name).read_bytes()).hexdigest() == digest
               for name, digest in FILES.items())


def present(package, names):
    result = subprocess.run(("ldd", str(package / "bin" / "abacus_2g")),
                            text=True, capture_output=True)
    for name in names:
        matches = (re.match(rf"\s*{re.escape(name)}\s+=>\s+(/\S+)", line)
                   for line in result.stdout.splitlines())
        if not any(match and pathlib.Path(match.group(1)).is_file() for match in matches):
            return False
    return True


def build_library(package, name, url, digest, sonames):
    dependencies = package / "dependencies"
    target = dependencies / name
    if all((target / "lib" / soname).is_file() for soname in sonames):
        print(f"Reusing package-local {name}: {target}")
        return
    archive = dependencies / (name + ".tar.gz")
    dependencies.mkdir(exist_ok=True)
    if archive.exists() and hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError(f"refusing to replace unverified archive: {archive}")
    if not archive.exists():
        partial = pathlib.Path(str(archive) + ".part")
        subprocess.run(("curl", "-f", "-L", "-C", "-", "-o", str(partial), url), check=True)
        if hashlib.sha256(partial.read_bytes()).hexdigest() != digest:
            raise ValueError(f"SHA-256 mismatch: {partial}")
        partial.replace(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != digest:
        raise ValueError(f"SHA-256 mismatch: {archive}")
    with tarfile.open(archive, "r:gz") as stream:
        members = stream.getmembers()
        roots = {pathlib.PurePosixPath(member.name).parts[0] for member in members}
        if (len(roots) != 1 or any(
            pathlib.PurePosixPath(member.name).is_absolute() or ".." in pathlib.PurePosixPath(member.name).parts
            for member in members)):
            raise ValueError(f"unsafe source archive: {archive}")
        source = dependencies / next(iter(roots))
        if source.exists():
            raise ValueError(f"refusing to overwrite existing source: {source}")
        stream.extractall(dependencies, filter="data")
    jobs = str(min(os.cpu_count() or 1, 4))
    if name.startswith("fftw"):
        subprocess.run(("./configure", f"--prefix={target}", "--enable-shared", "--disable-static",
                        "--enable-openmp"), cwd=source, check=True)
        subprocess.run(("make", "-j", jobs), cwd=source, check=True)
        subprocess.run(("make", "install"), cwd=source, check=True)
    else:
        subprocess.run(("make", "-j", jobs, "USE_OPENMP=1", "BINARY=64"), cwd=source, check=True)
        subprocess.run(("make", f"PREFIX={target}", "USE_OPENMP=1", "install"), cwd=source, check=True)
    if not all((target / "lib" / soname).is_file() for soname in sonames):
        raise ValueError(f"built {name} but required SONAME is missing under {target / 'lib'}")
    print(f"Built {name}: {target}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package", type=pathlib.Path)
    parser.add_argument("--basis", choices=("pw", "lcao"), default="lcao")
    parser.add_argument("--pp-orb-dir", type=pathlib.Path)
    parser.add_argument("--build-missing-libs", action="store_true",
                        help="build pinned FFTW/OpenBLAS only when not available in the current environment")
    args = parser.parse_args()
    package = args.package.resolve()
    if not (package / "bin" / "abacus_2g").is_file():
        parser.error("missing package-local ABACUS executable")
    if args.basis == "lcao":
        explicit = (args.pp_orb_dir or
                    (pathlib.Path(os.environ["ABACUS_PP_ORB_DIR"]) if os.environ.get("ABACUS_PP_ORB_DIR") else None))
        if explicit and not verified(explicit):
            parser.error(f"unverified LCAO assets in selected directory: {explicit}")
        candidates = (explicit,) if explicit else (SITE, package / "dependencies" / "PP_ORB")
        found = next((candidate for candidate in candidates if candidate and verified(candidate)), None)
        if found:
            print(f"Verified LCAO assets: {found.resolve()}")
        else:
            target = package / "dependencies" / "PP_ORB"
            target.mkdir(parents=True, exist_ok=True)
            for name, digest in FILES.items():
                path = target / name
                if path.exists() and hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    parser.error(f"refusing to replace unverified file: {path}")
                if not path.exists():
                    partial = pathlib.Path(str(path) + ".part")
                    subprocess.run(("curl", "-f", "-L", "-C", "-", "-o", str(partial), f"{UPSTREAM}/{name}"), check=True)
                    if hashlib.sha256(partial.read_bytes()).hexdigest() != digest:
                        parser.error(f"SHA-256 mismatch: {partial}")
                    partial.replace(path)
                if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
                    parser.error(f"SHA-256 mismatch: {path}")
            print(f"Verified LCAO assets: {target}")
    if args.build_missing_libs:
        for name, url, digest, sonames in LIBRARIES:
            if present(package, sonames):
                print(f"Reusing environment {name}: {', '.join(sonames)}")
            else:
                build_library(package, name, url, digest, sonames)


if __name__ == "__main__":
    main()

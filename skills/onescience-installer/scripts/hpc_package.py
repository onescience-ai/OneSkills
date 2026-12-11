"""Resolve an HPC build and its download address for either Installer entry point."""

import argparse
import json
from pathlib import Path
import re
from urllib.parse import urlsplit


INSTALLER = Path(__file__).resolve().parents[1]
PRIMITIVES = INSTALLER.parent / "onescience-primitives" / "assets" / "matchem" / "hpc_software"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def package_records(software, resource):
    if resource is not None:
        if not isinstance(resource, dict):
            raise ValueError("HPC primitive must be a resource object")
        if resource.get("name", "").lower() != software or resource.get("type") != "hpc_software_primitive":
            raise ValueError("HPC primitive does not match the requested software")
        content = resource.get("content")
        if isinstance(content, dict):
            installation = content.get("installation") or (content.get("metadata") or {}).get("installation")
            if installation:
                return installation["packages"], "primitive"

    metadata = PRIMITIVES / software / "metadata.json"
    if metadata.is_file():
        installation = read_json(metadata).get("installation")
        if installation:
            return installation["packages"], "primitive"

    for profile in read_json(INSTALLER / "assets" / "hpc_software_profiles.json"):
        if profile["id"] != software:
            continue
        url = profile["download"]["url"]
        archive = Path(urlsplit(url).path).name
        build = archive.removesuffix(".tar.gz")
        package = {"version": profile["version"], "build": build, "archive_name": archive, "package_url": url}
        if software == "gromacs":
            package["variant"] = "serial"
        return [package], "profile"
    raise ValueError(f"no HPC package records for {software}")


def resolve_package(software, *, resource=None, version=None, build=None, variant=None, package_url=None,
                    site_package_url=None):
    software = software.strip().lower()
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", software):
        raise ValueError("invalid HPC software name")

    records, source = package_records(software, resource)
    requested = {"version": version, "build": build, "variant": variant}
    matches = [record for record in records
               if all(value is None or record.get(field) == value for field, value in requested.items())]
    if len(matches) > 1:
        defaults = [record for record in matches if record.get("default") is True]
        if len(defaults) == 1:
            matches = defaults
    if len(matches) != 1:
        choices = ", ".join(record["build"] for record in matches or records)
        raise ValueError(f"select one matching build for {software}; available builds: {choices}")

    package = matches[0]
    archive = package["archive_name"]
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]*", package["build"]):
        raise ValueError("invalid HPC build name")
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._+-]*\.tar\.gz", archive):
        raise ValueError("invalid HPC archive name")
    url = package_url or site_package_url or package.get("package_url")
    parts = urlsplit(url or "")
    if parts.scheme not in {"https", "http"} or not parts.hostname:
        raise ValueError(f"no valid package URL for {software} build {package['build']}")
    if package_url:
        source = "user"
    elif site_package_url:
        source = "site"
    return {**package, "software": software, "package_url": url, "source": source}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("software")
    parser.add_argument("--resource", type=Path, help="matched HPC primitive entry from the handoff")
    parser.add_argument("--version")
    parser.add_argument("--build")
    parser.add_argument("--variant")
    parser.add_argument("--package-url")
    parser.add_argument("--site-package-url")
    args = parser.parse_args()
    try:
        result = resolve_package(
            args.software, resource=read_json(args.resource) if args.resource else None,
            version=args.version, build=args.build, variant=args.variant,
            package_url=args.package_url, site_package_url=args.site_package_url,
        )
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.exit(1, f"HPC package resolution failed: {error}\n")
    print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()

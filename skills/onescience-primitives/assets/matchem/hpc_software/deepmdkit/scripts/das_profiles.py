"""Small, versioned subset of DAS framework compatibility used by adapters."""

import json
import pathlib


PROFILES = pathlib.Path(__file__).resolve().parents[1] / "references" / "das_profiles.json"


def get_profile(version):
    profiles = json.loads(PROFILES.read_text(encoding="utf-8"))
    if version not in profiles:
        raise ValueError(f"unsupported DAS/DTK profile {version!r}; available: {', '.join(profiles)}")
    return profiles[version]

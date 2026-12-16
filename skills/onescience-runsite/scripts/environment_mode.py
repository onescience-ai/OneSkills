"""Resolve task environment options and render a bound environment setup."""

import os
import re
import shlex
from pathlib import Path


BASES = {"onescience": "OneScience", "flagos-onescience": "FlagOS-OneScience"}
BASE_ENV_DIR = "/work2/share/sghpc_sdk/Linux_x86_64/26.10/AIFramework/miniconda3/envs"
BASE_ACTIVATORS = {
    "onescience": f"{BASE_ENV_DIR}/only-onescience/activate-current.sh",
    "flagos-onescience": f"{BASE_ENV_DIR}/flgos-onescience/activate.sh",
}
SDK_OVERLAY_DIRS = ("ONESCIENCE_OVERLAY_ROOT", "ONESCIENCE_USER_VENV_ROOT", "ONESCIENCE_USER_CACHE_ROOT")


def local_sdk_overlay_profiles():
    activator = BASE_ACTIVATORS["onescience"]
    if not os.access(activator, os.R_OK):
        return {}
    return {"onescience": {
        "base_environment": "onescience",
        "detect": ["bash", "-c",
                   'script=$(readlink -f -- "$1") || exit 2; '
                   'release=$(basename -- "$(dirname -- "$script")"); '
                   'target=${ONESCIENCE_OVERLAY_ROOT:-$HOME/.venvs/onescience}/$release/$2; '
                   '[[ -e "$target" || -L "$target" ]]', "overlay-detect", activator, "{overlay_name}"],
        "create": ["bash", "-c", 'source "$1" --overlay "$2"', "overlay-create", activator, "{overlay_name}"],
        "install": ["bash", "-c", 'shift; exec python -m pip install "$@"', "overlay-install",
                    "{overlay_name}", "{packages}"],
        "sdk_dirs": {key: os.environ[key] for key in SDK_OVERLAY_DIRS if os.environ.get(key)},
        "login_libraries": ["libmsgpackc.so.2"],
        "detect_without_base": True,
        "activate_creates_overlay": True,
        "defer_compute_checks": True,
    }}


def environment_selection(spec, saved):
    resume = spec.get("resume_environment") is True
    mode = spec.get("environment_mode", saved.get("mode", "direct") if resume else "overlay")
    base = spec.get("base_environment", (saved.get("base_environment") if resume and mode == "overlay" else None))
    if mode == "direct" and base is None:
        return {"mode": "direct"}
    if mode == "overlay" and base is None:
        return {"mode": "overlay"}
    if mode == "overlay" and isinstance(base, str) and base in BASES:
        return {"mode": mode, "base_environment": base}
    raise ValueError("use environment_mode=direct or select a supported base_environment with overlay")


SELECTION_FIELDS = ("mode", "base_environment", "account", "overlay_name", "overlay_profile")


def environment_binding(runtime):
    environment = runtime.get("environment") or {}
    return {key: environment[key] for key in SELECTION_FIELDS if key in environment}


def select_environment_profile(selection, capabilities):
    profiles = capabilities.get("overlay") or {}
    direct = capabilities.get("direct", True) is True
    for base, profile in profiles.items():
        if base not in BASES:
            raise ValueError(f"unsupported Overlay base: {base}")
        validate_overlay_profile(profile, base)
    base = selection.get("base_environment")
    if selection["mode"] == "direct":
        if direct:
            return selection, None
        reason = "direct_environment_unavailable"
        next_action = "choose_environment_mode"
    else:
        if base is not None and base in profiles:
            return selection, None
        preferred = capabilities.get("default_base_environment")
        if base is None and (preferred in profiles or len(profiles) == 1):
            return {**selection, "base_environment": preferred if preferred in profiles else next(iter(profiles))}, None
        reason = "overlay_profile_missing" if base is not None or not profiles else None
        next_action = "choose_base_environment"
    candidates = [{"environment_mode": "overlay", "base_environment": item, "label": BASES[item]}
                  for item in BASES if item in profiles]
    pending = {"status": "partial", "next_action": next_action if candidates else "resolve_environment_profiles",
               "candidates": candidates}
    if reason:
        pending["reason"] = reason
    return None, pending


def overlay_name(account, base):
    if base not in BASES or not isinstance(account, str) or not re.fullmatch(r"[A-Za-z0-9_.@-]+", account):
        raise ValueError("a valid target account and Overlay base are required")
    return f"{account}-{base}"


def validate_overlay_profile(profile, base):
    if not isinstance(profile, dict) or profile.get("base_environment") != base:
        raise ValueError("the selected base needs its site Overlay profile")
    sdk_dirs = profile.get("sdk_dirs", {})
    if (not isinstance(sdk_dirs, dict) or any(
            key not in SDK_OVERLAY_DIRS or not isinstance(path, str) or not Path(path).is_absolute()
            for key, path in sdk_dirs.items())):
        raise ValueError("SDK Overlay directories must use absolute paths")
    libraries = profile.get("login_libraries", [])
    if not isinstance(libraries, list) or any(
            not isinstance(item, str) or not re.fullmatch(r"[A-Za-z0-9_.+-]+\.so(?:\.[0-9]+)*", item)
            for item in libraries):
        raise ValueError("Overlay login_libraries must contain exact shared library names")
    for field in ("detect", "create", "install"):
        command = profile.get(field)
        if (not isinstance(command, list) or not command
                or any(not isinstance(word, str) or not word for word in command)
                or "{overlay_name}" not in command):
            raise ValueError(f"the site Overlay {field} command needs argv and an overlay name")
        if field == "install" and command.count("{packages}") != 1:
            raise ValueError("the Overlay install command needs one packages argument placeholder")
    for field in ("detect_without_base", "activate_creates_overlay", "defer_compute_checks"):
        if field in profile and type(profile[field]) is not bool:
            raise ValueError(f"Overlay {field} must be a boolean")
    if profile.get("activate_creates_overlay") and not profile.get("detect_without_base"):
        raise ValueError("Overlay activation-managed creation requires standalone detection")
    return profile


def overlay_activation_command(base, name=None):
    arguments = ["--"] if name is None else ["--overlay", name]
    return shlex.join(["source", BASE_ACTIVATORS[base], *arguments]) + " || exit 1"


def overlay_shell_setup(environment, binding):
    base = environment["base_environment"]
    profile = validate_overlay_profile(environment.get("overlay_profile"), base)
    account = environment["account"]
    name = overlay_name(account, base)
    if (binding["account"] != account or binding["base_environment"] != base
            or binding["overlay_name"] != name or type(binding["use_overlay"]) is not bool
            or binding.get("activation_script") != BASE_ACTIVATORS[base]):
        raise ValueError("the Overlay binding differs from the selected site, account or base")
    commands = [f'[ "$(id -un)" = {shlex.quote(account)} ] || exit 1']
    commands.extend(shlex.join(["export", f"{key}={value}"]) for key, value in profile.get("sdk_dirs", {}).items())
    if base == "onescience":
        if "ONESCIENCE_USER_VENV_ROOT" in profile.get("sdk_dirs", {}) and "ONESCIENCE_OVERLAY_ROOT" not in profile["sdk_dirs"]:
            commands.append('export ONESCIENCE_OVERLAY_ROOT="$ONESCIENCE_USER_VENV_ROOT"')
        commands.append("unset ONESCIENCE_BASE_PREFIX")
    return commands


def overlay_initialization(environment, binding):
    commands = overlay_shell_setup(environment, binding)
    name = binding["overlay_name"] if binding["use_overlay"] else None
    commands.append(overlay_activation_command(environment["base_environment"], name))
    return "\n".join(commands)


def overlay_module_setup(target):
    return [shlex.join(["module", "load", name]) for name in target["modules"]]

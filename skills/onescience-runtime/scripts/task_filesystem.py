"""Launch a task command with a private mount namespace and explicit file access."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile


SYSTEM_DIRS = ("/usr", "/bin", "/sbin", "/lib", "/lib32", "/lib64")
SYSTEM_FILES = (
    "/etc/ld.so.cache", "/etc/passwd", "/etc/group", "/etc/nsswitch.conf",
    "/etc/hosts", "/etc/resolv.conf", "/etc/localtime", "/etc/ssl/certs", "/etc/alternatives/python3",
)
PROTECTED_ROOTS = ("/", "/home", "/public", "/public/home", "/root", "/tmp", "/var", "/var/tmp")
DEVICE_PREFIXES = ("/dev/nvidia", "/dev/dri/renderD", "/dev/kfd", "/dev/hcu", "/dev/hycu")


def within(path, root):
    root = Path(root)
    return path == root or root in path.parents


def absolute_path(value):
    if not isinstance(value, str) or not Path(value).is_absolute() or ".." in Path(value).parts:
        raise ValueError("filesystem policy requires absolute paths")
    return Path(value)


def normalize_policy(value):
    if not isinstance(value, dict) or set(value) - {"write_root", "read_only", "devices", "allocated_dcu"}:
        raise ValueError("invalid task filesystem policy")
    root = str(absolute_path(value.get("write_root")))
    result = {"write_root": root}
    for field in ("read_only", "devices"):
        entries = value.get(field, [])
        if not isinstance(entries, list):
            raise ValueError(f"filesystem policy {field} must be a list")
        result[field] = sorted({str(absolute_path(entry)) for entry in entries})
    if "allocated_dcu" in value:
        if value["allocated_dcu"] is not True or result["devices"]:
            raise ValueError("allocated DCU policy requires scheduler-selected devices")
        result["allocated_dcu"] = True
    return result


def allocated_dcu_devices():
    job_gpus = os.environ.get("SLURM_JOB_GPUS", "")
    if not os.environ.get("SLURM_JOB_ID") or not job_gpus.isdecimal():
        raise ValueError("the filesystem policy requires a single Slurm-allocated DCU")
    accessible = []
    for node in sorted(Path("/dev/dri").glob("renderD*")):
        if node.is_symlink() or not stat.S_ISCHR(node.stat().st_mode):
            continue
        try:
            fd = os.open(node, os.O_RDWR | os.O_CLOEXEC)
        except PermissionError:
            continue
        os.close(fd)
        accessible.append(str(node))
    if len(accessible) != 1:
        raise ValueError(f"Slurm must restrict access to one DCU render device; found {len(accessible)}")
    return ["/dev/kfd", *accessible]


def check_tree(root, *, read_only=False):
    """Reject special files and writable hard links that alias another tree."""
    def check(path, info):
        if stat.S_ISREG(info.st_mode):
            if not read_only and info.st_nlink != 1:
                raise ValueError(f"hard-linked file in task workspace: {path}")
        elif not (stat.S_ISDIR(info.st_mode) or stat.S_ISLNK(info.st_mode)):
            raise ValueError(f"unsupported file in sandbox mount: {path}")
    if root.is_file():
        check(root, root.lstat())
        return
    device = root.stat().st_dev
    for current, directories, files in os.walk(root, followlinks=False, onerror=_raise):
        for name in (*directories, *files):
            path = Path(current, name)
            info = path.lstat()
            if info.st_dev != device:
                raise ValueError(f"nested filesystem in sandbox mount: {path}")
            check(path, info)


def _raise(error):
    raise error


def safe_read_mount(path, root, home):
    source = path.resolve(strict=True)
    if within(root, source) or within(home, source):
        raise ValueError(f"read-only mount would expose a parent directory: {path}")
    if within(source, home):
        relative = source.relative_to(home)
        if len(relative.parts) < 2 or relative.parts[0] not in {".conda", ".local", ".cache"}:
            raise ValueError(f"read-only mount points into the protected home: {path}")
    if within(path, root) or within(source, root):
        raise ValueError(f"read-only mount overlaps the task workspace: {path}")
    if within(source, "/dev") or within(source, "/proc") or within(source, "/sys"):
        raise ValueError(f"invalid read-only input: {path}")
    check_tree(source, read_only=True)
    return source


def launcher(policy, cwd, argv, *, allow_control=False, passwd_fd=None):
    policy = normalize_policy(policy)
    root = Path(policy["write_root"])
    home = Path.home().resolve()
    if (root.resolve(strict=True) != root or not root.is_dir()
            or within(root, "/proc") or within(root, "/sys")
            or within(root, "/dev") or within(root, "/usr") or within(root, "/etc")
            or str(root) in PROTECTED_ROOTS or within(home, root) or root == home / "workspace"):
        raise ValueError("a dedicated task directory is required")
    work = absolute_path(cwd).resolve(strict=True)
    if not work.is_dir() or not within(work, root):
        raise ValueError("command working directory escapes the task workspace")
    bwrap = shutil.which("bwrap", path="/usr/bin:/bin")
    if not bwrap:
        raise ValueError("filesystem isolation requires Bubblewrap at the execution target")
    check_tree(root)
    command = [
        bwrap, "--unshare-user", "--unshare-pid", "--unshare-ipc", "--new-session",
        "--die-with-parent", "--cap-drop", "ALL",
        "--proc", "/proc", "--dev", "/dev", "--tmpfs", "/dev/shm",
    ]
    supported = subprocess.run([bwrap, "--help"], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               universal_newlines=True, env={"PATH": "/usr/bin:/bin"}, check=True).stdout
    if "--disable-userns" in supported:
        command.append("--disable-userns")
    for name in (*SYSTEM_DIRS, *SYSTEM_FILES):
        path = Path(name)
        if path.exists() and not within(home, path.resolve()):
            command.extend(("--ro-bind", name, name))
    scratch = root / ".task-scratch"
    scratch.mkdir(mode=0o700, exist_ok=True)
    if scratch.is_symlink() or not scratch.is_dir():
        raise ValueError("invalid task temporary directory")
    if policy.get("allocated_dcu"):
        command.extend(("--bind", str(scratch), "/tmp"))
    elif within(root, "/tmp"):
        command.extend(("--dir", "/tmp"))
    for item in policy["read_only"]:
        path = Path(item)
        source = safe_read_mount(path, root, home)
        if within(path, home) and path != source:
            raise ValueError(f"symbolic alias for a home mount: {path}")
        if any(within(path, name) for name in ("/dev", "/proc", "/sys")):
            raise ValueError(f"reserved sandbox location for read-only input: {path}")
        command.extend(("--ro-bind", str(source), str(path)))
    devices = policy["devices"]
    sys_paths = ["/sys/devices", "/sys/class", "/sys/bus"]
    if policy.get("allocated_dcu"):
        devices = allocated_dcu_devices()
        sys_paths.extend(("/sys/dev/char", "/sys/module/hycu/version"))
        if passwd_fd is None:
            raise ValueError("isolated DCU launch requires a read-only account record")
        command.extend(("--ro-bind-data", str(passwd_fd), "/etc/passwd"))
        if Path("/usr/local").is_dir():
            command.extend(("--tmpfs", "/usr/local"))
    if devices:
        for path in sys_paths:
            if Path(path).exists():
                command.extend(("--ro-bind", path, path))
    for item in devices:
        node = Path(item)
        if (not item.startswith(DEVICE_PREFIXES) or node.is_symlink()
                or not stat.S_ISCHR(node.stat().st_mode)):
            raise ValueError(f"invalid accelerator device: {node}")
        command.extend(("--dev-bind", item, item))
    command.extend(("--bind", str(root), str(root), "--chdir", str(work)))
    # Runtime records and the launch policy remain under the control plane.
    for name in (".onescience", ".onescience-jobs"):
        control = root / name
        if control.exists():
            if control.is_symlink() or not control.is_dir():
                raise ValueError(f"invalid task control directory: {control}")
            if not allow_control:
                command.extend(("--ro-bind", str(control), str(control)))
    for name, value in {
        "PATH": os.environ.get("PATH", "/usr/bin:/bin"),
        "TMPDIR": str(scratch),
        "XDG_CACHE_HOME": str(scratch),
        "HF_HOME": str(scratch / "huggingface"),
        "TORCH_HOME": str(scratch / "torch"),
        "PYTHONNOUSERSITE": "1",
        "BASH_ENV": "/dev/null",
    }.items():
        command.extend(("--setenv", name, value))
    for name, value in os.environ.items():
        if name.startswith(("PMI_", "PMIX_", "CUDA_", "HIP_", "ROCR_", "OMP_", "NCCL_", "UCX_")) or name in {
            "SLURM_JOB_ID", "SLURM_JOB_NODELIST", "SLURM_PROCID", "SLURM_LOCALID", "SLURM_NODEID",
            "SLURM_NTASKS", "SLURM_CPUS_PER_TASK", "SLURM_JOB_PARTITION", "SLURM_JOB_GPUS", "MASTER_ADDR", "MASTER_PORT", "GPU_DEVICE_ORDINAL", "LANG",
            "LD_LIBRARY_PATH", "ONECODE_TENSORBOARD_DIR", "ONECODE_RUNTIME_MANIFEST",
            "ONESCIENCE_DATASETS_DIR", "ONESCIENCE_MODELS_DIR",
        }:
            command.extend(("--setenv", name, value))
    return [*command, "--", *argv]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    policy = parser.add_mutually_exclusive_group(required=True)
    policy.add_argument("--policy")
    policy.add_argument("--policy-file", type=Path)
    parser.add_argument("--cwd", required=True)
    parser.add_argument("--control", action="store_true")
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = args.command[1:] if args.command[:1] == ["--"] else args.command
    try:
        payload = args.policy_file.read_text() if args.policy_file else args.policy
        if not command:
            raise ValueError("missing sandbox command")
        policy = normalize_policy(json.loads(payload))
        with ExitStack() as files:
            passwd_fd = None
            if policy.get("allocated_dcu"):
                import pwd

                user = pwd.getpwuid(os.getuid())
                account_home = Path(policy["write_root"]) / ".task-scratch"
                account = f"{user.pw_name}:x:{user.pw_uid}:{user.pw_gid}::{account_home}:/bin/sh\n"
                passwd = files.enter_context(tempfile.TemporaryFile())
                passwd.write(os.fsencode(account))
                passwd.seek(0)
                passwd_fd = passwd.fileno()
            argv = launcher(policy, args.cwd, command, allow_control=args.control, passwd_fd=passwd_fd)
            descriptors = () if passwd_fd is None else (passwd_fd,)
            return subprocess.run(argv, env={"PATH": "/usr/bin:/bin"}, pass_fds=descriptors).returncode
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(f"task filesystem isolation: {error}", file=sys.stderr)
        return 125


if __name__ == "__main__":
    sys.exit(main())

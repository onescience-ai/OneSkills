#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""OneScience 远程工作台探测：枚举平台 SSH 连接、只读探测软件矩阵、输出推荐依据。

边界：只做 `command -v` / `module avail` / 加速器列表等只读探测；不安装、不提交作业、
不修改远端状态。连接枚举以账号注册表 `platform-config/<acct>.json` 为主源、
`~/.ssh/config` 为辅源；私钥只按其中记录的路径引用，脚本不读取、不打印密钥内容。

用法：
  python probe_remote_env.py list-connections
  python probe_remote_env.py probe --needs vasp,lammps
  python probe_remote_env.py probe --needs vasp --conn xsl15389127580 --timeout 30
  python probe_remote_env.py probe --needs vasp,lammps --timeout 25 --retries 2
  python probe_remote_env.py probe --needs vasp --cache ./onescience.probe_cache.json
"""
import argparse
import glob
import json
import os
import re
import shlex
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

CONFIG_PATH = os.path.expanduser("~/.ssh/config")

# 软件名 -> 远端可探测的标志性命令/模块关键字
SOFTWARE_SIGNATURES = {
    "vasp": ["vasp_std", "vasp_gam", "vasp_ncl"],
    "qe": ["pw.x", "cp.x"],
    "cp2k": ["cp2k.popt", "cp2k.psmp"],
    "lammps": ["lmp", "lammps"],
    "gpaw": ["gpaw"],
    "abacus": ["abacus"],
    "vaspkit": ["vaspkit"],
}
# 模块名粗匹配（module avail 输出）
MODULE_PATTERNS = r"vasp[\w.-]*|lammps[\w.-]*|cp2k[\w.-]*|quantum[-\s]?espresso[\w.-]*|gpaw[\w.-]*|abacus[\w.-]*|openmpi[\w.-]*|dtk[\w.-]*|rocm[\w.-]*|cuda[\w.-]*"

# 探测失败分类：并发/负载下 SSH 握手易瞬时超时，这类是"未验证"而非"确认不可达"，
# 可重试；认证类失败是确定性的（重试也不会变），不重试、直接如实标注。
TRANSIENT_TOKENS = ("timed out", "timeout", "connection reset", "connection closed",
                    "connection refused", "no route to host", "broken pipe",
                    "kex_exchange_identification", "could not resolve", "temporary failure")
AUTHFAIL_TOKENS = ("permission denied", "publickey", "no such identity",
                   "too many authentication failures", "host key verification failed",
                   "authentication failed")


def classify_probe_failure(out):
    """把"远端命令没跑起来"的失败分成 auth_failed（确定性）与 timeout（可重试）。"""
    low = (out or "").lower()
    if any(t in low for t in AUTHFAIL_TOKENS):
        return "auth_failed"
    if any(t in low for t in TRANSIENT_TOKENS):
        return "timeout"
    # 无法归类时按可重试处理，避免把一次抖动误判成永久不可达。
    return "timeout"


def parse_platform_blocks(text):
    """解析平台写入的 `# >>> opencode ssh <name>` 块；同 Host 多连接靠块名区分。"""
    conns = []
    for m in re.finditer(r"# >>> opencode ssh (.+?)\n(.*?)# <<< opencode ssh", text, re.S):
        name, body = m.group(1).strip(), m.group(2)
        conn = {"name": name}
        for line in body.splitlines():
            line = line.strip()
            low = line.lower()
            if low.startswith("host ") and "hostname" not in low:
                conn.setdefault("host", line.split(None, 1)[1])
            elif low.startswith("hostname"):
                conn["host"] = line.split(None, 1)[1]
            elif low.startswith("user "):
                conn["user"] = line.split(None, 1)[1]
            elif low.startswith("port "):
                conn["port"] = line.split(None, 1)[1]
            elif low.startswith("identityfile"):
                conn["identity_file"] = os.path.expandvars(line.split(None, 1)[1])
            elif low.startswith("# remoteworkdir"):
                wps = line.split()
                if len(wps) > 2:
                    conn["remote_work_dir"] = " ".join(wps[2:])
        conn.setdefault("port", "22")
        conn.setdefault("host", conn.get("name"))
        if conn.get("user"):
            conns.append(conn)
    return conns


def parse_plain_hosts(text):
    """无平台标记时退回解析标准 Host 别名块（跳过通配）。"""
    conns, cur = [], None
    for line in text.splitlines():
        s = line.strip()
        if s.lower().startswith("host ") and "*" not in s:
            if cur:
                conns.append(cur)
            cur = {"name": s.split(None, 1)[1], "port": "22"}
        elif cur:
            low = s.lower()
            if low.startswith("hostname"):
                cur["host"] = s.split(None, 1)[1]
            elif low.startswith("user "):
                cur["user"] = s.split(None, 1)[1]
            elif low.startswith("port "):
                cur["port"] = s.split(None, 1)[1]
            elif low.startswith("identityfile"):
                cur["identity_file"] = os.path.expandvars(s.split(None, 1)[1])
    if cur:
        conns.append(cur)
    for c in conns:
        c.setdefault("host", c["name"])
    return [c for c in conns if c.get("user")]


def _read_config_text(path, seen_files):
    """读取一个 ssh config 文件文本；路径无效/已读过/非普通文件/读失败均返回 None。"""
    if not path:
        return None
    try:
        rp = os.path.realpath(os.path.expanduser(path))
    except (OSError, ValueError):
        return None
    if rp in seen_files or not os.path.isfile(rp):
        return None
    seen_files.add(rp)
    try:
        with open(rp, encoding="utf-8", errors="replace") as stream:
            return stream.read()
    except OSError:
        return None


def _include_targets(text, base_dir):
    """解析 ssh config 的 `Include` 指令，展开通配后返回被包含文件路径列表。"""
    out = []
    for line in (text or "").splitlines():
        s = line.strip()
        if s.lower().startswith("include ") or s.lower().startswith("include\t"):
            for token in s.split(None, 1)[1].split():
                token = os.path.expandvars(os.path.expanduser(token))
                if not os.path.isabs(token) and base_dir:
                    token = os.path.join(base_dir, token)
                out.extend(glob.glob(token))
    return out


def _platform_ssh_home():
    """OneCode 在每个会话注入 `ONECODE_PLATFORM_SSH_HOME`，指向当前账号的平台 SSH
    目录 `<base>/platform-ssh/<acct>`。据此可唯一定位当前账号，且不依赖 ~/.ssh/config
    是否为空——未添加个人 SSH 的用户（如仅有预置连接者）也能拿到预置。兼容旧变量名。"""
    return os.environ.get("ONECODE_PLATFORM_SSH_HOME") or os.environ.get("ONESCIENCE_PLATFORM_SSH_HOME")


def _registry_config_path():
    """由 ONECODE_PLATFORM_SSH_HOME 反推账号注册表 `platform-config/<acct>.json` 路径。
    该注册表是 OneCode 资源配置页与 /global/ssh/targets 的权威数据源，个人与预置连接
    都在其 `ssh` 字段内；只取当前账号一份，绝不广扫 platform-ssh/* 以免串入他人账号。"""
    home = _platform_ssh_home()
    if not home:
        return None
    home = os.path.expandvars(os.path.expanduser(home)).rstrip("/\\")
    acct = os.path.basename(home)
    if not acct.startswith("acct-"):
        return None
    base = os.path.dirname(os.path.dirname(home))  # 去掉 <acct> 与 platform-ssh 两级
    return os.path.join(base, "platform-config", acct + ".json")


def parse_registry_ssh(json_path):
    """解析账号注册表 `platform-config/<acct>.json` 的 `ssh` 字典，返回已启用的连接。
    仅用于枚举候选（含预置 scnet）；走 SSH 还是 MCP 由上层按 access_mode 决定，此处
    不判可达性——预置连接若用 ssh 探会因缺私钥/仅 MCP 而误判不可达，反而又被漏列。"""
    try:
        data = json.load(open(json_path, encoding="utf-8", errors="replace"))
    except (OSError, ValueError):
        return []
    ssh = data.get("ssh") if isinstance(data, dict) else None
    if not isinstance(ssh, dict):
        return []
    conns = []
    for name, e in ssh.items():
        if not isinstance(e, dict) or e.get("enabled") is False:
            continue
        auth = e.get("auth") or {}
        conn = {
            "name": name,
            "host": e.get("hostName") or e.get("host") or name,
            "user": e.get("username") or "",
            "port": str(e.get("port") or "22"),
        }
        if auth.get("keyPath"):
            conn["identity_file"] = auth.get("keyPath")
        if e.get("remotePath"):
            conn["remote_work_dir"] = e.get("remotePath")
        if conn["user"]:
            conns.append(conn)
    return conns


def _load_ssh_config(path, seen_files):
    """解析 `~/.ssh/config` 及其 `Include` 链，返回连接列表（去重由调用方处理）。"""
    out = []
    text = _read_config_text(path, seen_files)
    if text is None:
        return out
    out.extend(parse_platform_blocks(text) or parse_plain_hosts(text))
    base_dir = os.path.dirname(os.path.realpath(os.path.expanduser(path)))
    for inc in _include_targets(text, base_dir):
        out.extend(_load_ssh_config(inc, seen_files))
    return out


def load_connections(path=CONFIG_PATH):
    """枚举当前账号可用的平台 SSH 连接：
    主源=账号注册表 `platform-config/<acct>.json`（由会话环境变量
    `ONECODE_PLATFORM_SSH_HOME` 唯一定位当前账号，含预置连接，且不依赖 ~/.ssh/config
    是否为空）；辅源=`~/.ssh/config`（含 Include），用于覆盖未进注册表的手动 host。
    合并后按连接 name 去重，主源优先。
    兜底：若容器沙箱未挂载 platform-config/ 导致注册表不可达，但会话已认证
    （ONECODE_PLATFORM_SSH_HOME 存在），则注入最小预置条目（仅供弹窗展示，
    选中后走 MCP 不需要 SSH 详情）。"""
    conns, names = [], set()

    def ingest(items):
        for c in items:
            key = c.get("name") or (c.get("user"), c.get("host"), c.get("port"))
            if key in names:
                continue
            names.add(key)
            conns.append(c)

    reg = _registry_config_path()
    if reg:
        ingest(parse_registry_ssh(reg))
    ingest(_load_ssh_config(path, set()))
    # 兜底：会话已认证但未拿到预置 scnet（容器未挂载 platform-config）
    # → 注入最小条目，弹窗展示为“预置工作台”，选中后走 MCP 不需 SSH 详情。
    if _platform_ssh_home() and "scnet" not in names:
        conns.append({"name": "scnet", "preset": True,
                      "description": "平台预置工作台"})
    return conns


def build_remote_probe(needs, site_only=False):
    parts = ["echo ARCH=$(uname -m)"]
    if site_only:
        parts.append('printf "WORK_HOME:%s\\n" "$HOME"')
        parts.append('printf "SHARED_ROOT:ONESCIENCE_DATASETS_DIR=%s\\n" "${ONESCIENCE_DATASETS_DIR:-}"')
        parts.append('printf "SHARED_ROOT:ONESCIENCE_MODELS_DIR=%s\\n" "${ONESCIENCE_MODELS_DIR:-}"')
    else:
        safe = [n for n in needs if re.fullmatch(r"[a-z0-9._-]{1,32}", n)]
        for sw in sorted(set(safe)):
            for sig in SOFTWARE_SIGNATURES.get(sw, [sw]):
                parts.append(f"command -v {sig} >/dev/null 2>&1 && echo HIT:{sw}:{sig}")
        parts.append(f"module avail 2>&1 | grep -oiE '{MODULE_PATTERNS}' | sort -u | head -20 | sed 's/^/MOD:/'")
        from runsite_config import remote_hardware_probe
        parts.append(remote_hardware_probe({"dcu": "DCU:detected", "gpu": "GPU:detected"}))
        parts.append("command -v conda >/dev/null 2>&1 && echo CONDA:yes")
    parts.append("command -v sbatch >/dev/null 2>&1 && echo SLURM:yes")
    parts.append("sinfo --noheader --format='%P|%G|%a|%D' 2>/dev/null | sed 's/^/PARTITION:/'")
    if site_only:
        parts.append("scontrol -o show partition 2>/dev/null | sed 's/^/PARTITION_DETAILS:/'")
        parts.append("sed 's/^/PARTITION_MEMORY_POLICY:/' /public/slurm_share/etc/luaconfig/partDefMemPerCpuConf 2>/dev/null")
        parts.append('sacctmgr -n -P show user "$(id -un)" format=DefaultAccount 2>/dev/null | sed "s/^/SLURM_ACCOUNT:/"')
    inner = "; ".join(parts)
    # HPC 上的 `module` 通常是登录 shell 里才定义的函数；非交互 ssh 直接跑拿不到
    # module，因此在远端用 `bash -lc` 走一次登录 shell 以初始化 Environment Modules。
    return "bash -lc " + shlex.quote(inner)


def resolve_identity(conn):
    """解析可用私钥：优先在 ~/.ssh/identities 真实密钥目录按 basename / 用户名匹配
    （平台 config 的 IdentityFile 常指向已失效的 .local 旧路径，那里即使存在也可能是
    坏密钥导致超时/拒绝）；identities 无匹配时才回退 config 的 IdentityFile。"""
    ident = conn.get("identity_file")
    iddir = os.path.join(os.path.expanduser("~"), ".ssh", "identities")
    if os.path.isdir(iddir):
        base = os.path.basename(ident) if ident else ""
        user = (conn.get("user") or "").lower()
        cands = sorted(os.path.join(iddir, f) for f in os.listdir(iddir))
        if base:
            for f in cands:
                if os.path.basename(f) == base:
                    return f
        if user:
            for f in cands:
                if user in os.path.basename(f).lower():
                    return f
    if ident and os.path.exists(ident):
        return ident
    return None


def probe_connection(conn, needs, timeout, retries=2, site_only=False):
    if not conn.get("user") or not conn.get("host"):
        return {"name": conn.get("name", "unknown"), "reachable": False,
                "state": "platform_transport_required", "unverified": True,
                "recommendable": False, "software": {}, "accelerators": [],
                "modules": [], "evidence": [], "score": 0,
                "reason": "This connection has no SSH host/user. Use compute_select for account-scoped resources and the selected transport for verification; do not infer it is unreachable."}
    ident = resolve_identity(conn)
    argv = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=no",
            "-o", "UserKnownHostsFile=/dev/null", "-o", f"ConnectTimeout={min(15, timeout)}",
            "-p", str(conn.get("port", "22"))]
    if ident:
        argv += ["-i", ident]
    argv += [f"{conn['user']}@{conn['host']}", build_remote_probe(needs, site_only)]
    result = {"name": conn["name"], "user": conn["user"], "host": conn["host"],
              "port": conn["port"], "reachable": False, "state": "unknown",
              "unverified": False, "recommendable": False, "software": {},
              "accelerators": [], "modules": [], "evidence": [], "score": 0, "reason": ""}

    # 只有"远端命令真正跑起来"（首行回显 ARCH=）才算可达；瞬时超时可重试，
    # 认证失败为确定性错误不重试。单次超时不得直接判 unreachable。
    attempts, kind, lines, last_err = 0, "timeout", [], ""
    while True:
        attempts += 1
        try:
            p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
        except (subprocess.TimeoutExpired, OSError) as e:
            kind, last_err, lines = "timeout", str(e)[:200], []
        else:
            out = (p.stdout or "") + "\n" + (p.stderr or "")
            lines = [l.strip() for l in out.splitlines() if l.strip()]
            if any(l.startswith("ARCH=") for l in lines):
                kind = "ok"
                break
            kind = classify_probe_failure(out)
            last_err = out.strip()[:200] or "ssh failed"
        if kind == "auth_failed":
            break  # 确定性失败，重试无意义
        if attempts <= retries:
            time.sleep(min(2 * attempts, 6))
            continue
        break
    result["attempts"] = attempts

    if kind != "ok":
        result["state"] = kind
        result["reachable"] = False
        result["unverified"] = (kind == "timeout")
        result["error"] = last_err
        if kind == "auth_failed":
            result["reason"] = "认证失败（确定性，需修复密钥/账号）"
        else:
            result["reason"] = f"探测超时/连接失败，未完成验证（已重试 {attempts} 次，不可断定为不可达）"
        return result

    hits, mods, accs = [], [], []
    for l in lines:
        if l.startswith("HIT:"):
            hits.append(l)
        elif l.startswith("MOD:"):
            mods.append(l[4:])
        elif l.startswith(("GPU:", "DCU:")):
            accs.append(l)
        elif l.startswith("ARCH="):
            result["arch"] = l.split("=", 1)[1]
        elif l.startswith("PARTITION:"):
            result.setdefault("partitions", []).append(l.removeprefix("PARTITION:"))
        elif l.startswith("PARTITION_DETAILS:"):
            result.setdefault("partition_details", []).append(l.removeprefix("PARTITION_DETAILS:"))
        elif l.startswith("PARTITION_MEMORY_POLICY:"):
            result.setdefault("partition_memory_policy", []).append(l.removeprefix("PARTITION_MEMORY_POLICY:"))
        elif l.startswith("SLURM_ACCOUNT:"):
            result["slurm_default_account"] = l.removeprefix("SLURM_ACCOUNT:").strip()
        elif l.startswith("WORK_HOME:"):
            result["home_dir"] = l.removeprefix("WORK_HOME:")
        elif l.startswith("SHARED_ROOT:"):
            key, _, value = l.removeprefix("SHARED_ROOT:").partition("=")
            if key in {"ONESCIENCE_DATASETS_DIR", "ONESCIENCE_MODELS_DIR"} and value:
                result.setdefault("target_env", {})[key] = value
        elif l.startswith(("SLURM:", "CONDA:")):
            accs.append(l)
    # reachable 必须以"远端命令真正执行"为准：probe 首行 echo ARCH=，只有认证通过、
    # 命令跑起来才会有 ARCH= 行。ssh 认证失败时只会吐 stderr 告警（no such identity /
    # Permission denied），绝不能把这些告警当成功，否则会把连不上的主机探成 reachable。
    result["reachable"] = True
    result["state"] = "ok"
    for h in hits:
        _, sw, sig = h.split(":", 2)
        result["software"].setdefault(sw, []).append(sig)
    result["modules"] = sorted(set(mods))[:20]
    result["accelerators"] = accs[:8]
    result["evidence"] = hits[:12]
    score = 1 if result["reachable"] else 0
    satisfied, missing = [], []
    for n in needs:
        found = bool(result["software"].get(n)) or any(
            n in m.lower() or n.replace("qe", "espresso") in m.lower() for m in result["modules"])
        (satisfied if found else missing).append(n)
        score += 10 if found else 0
    result["satisfied_needs"] = satisfied
    result["missing_needs"] = missing
    result["score"] = score
    # recommendable：只有确实可连通且满足至少一项目标商软需求的连接，才可被标为推荐；
    # "可达但未检到目标软件"的连接不具推荐资格，避免 fail-open 误导用户。
    result["recommendable"] = bool(result["reachable"] and satisfied)
    if satisfied:
        result["reason"] = "已具备 " + "、".join(satisfied)
        if missing:
            result["reason"] += "；缺 " + "、".join(missing)
    elif missing:
        result["reason"] = "可连通但未检到 " + "、".join(missing) + "（不具推荐资格，可能需安装）"
    else:
        result["reason"] = "可连通"
    if accs:
        result["reason"] += "；" + "; ".join(a.split(":", 1)[-1].strip() for a in accs[:2])
    return result


def main():
    ap = argparse.ArgumentParser(description="OneScience remote workbench probe")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list-connections", help="枚举当前账号可用的平台 SSH 连接（注册表 platform-config 为主源 + ~/.ssh/config 辅源）")
    pp = sub.add_parser("probe", help="只读探测各连接软件矩阵并给出推荐")
    pp.add_argument("--needs", default="", help="逗号分隔的软件需求，如 vasp,lammps")
    pp.add_argument("--conn", action="append", default=[], help="只探测指定连接名（可多次）")
    pp.add_argument("--timeout", type=int, default=20, help="单连接探测超时秒数")
    pp.add_argument("--retries", type=int, default=2, help="瞬时超时/连接失败的额外重试次数（认证失败不重试）")
    pp.add_argument("--cache", default="", help="探测结果缓存 JSON 路径")
    pp.add_argument("--max-age", type=int, default=6 * 3600, help="缓存有效期秒数")
    args = ap.parse_args()

    if args.cmd == "list-connections":
        print(json.dumps(load_connections(), ensure_ascii=False, indent=2))
        return

    conns = load_connections()
    if args.conn:
        conns = [c for c in conns if c["name"] in args.conn]
    needs = [n.strip().lower() for n in args.needs.split(",") if n.strip()]
    for n in needs:
        if not re.fullmatch(r"[a-z0-9._-]{1,32}", n):
            sys.exit(f"非法需求标识: {n}")

    cache, cache_path = None, args.cache or None
    if cache_path and os.path.exists(cache_path):
        try:
            data = json.load(open(cache_path, encoding="utf-8"))
            fresh = time.time() - data.get("generated_at", 0) <= args.max_age
            same_needs = sorted(data.get("needs", [])) == sorted(needs)
            known = {c["name"] for c in conns}
            cached_names = {r["name"] for r in data.get("connections", [])}
            cached_incomplete = any(r.get("unverified") for r in data.get("connections", []))
            if fresh and same_needs and known <= cached_names and not cached_incomplete:
                cache = data
        except Exception:
            cache = None

    if cache:
        result = cache
        result["from_cache"] = True
    else:
        # 并发探测各连接，使总耗时≈单个最慢连接，避免多连接串行超过平台 bash 工具超时。
        with ThreadPoolExecutor(max_workers=max(1, min(6, len(conns) or 1))) as ex:
            results = list(ex.map(
                lambda c: probe_connection(c, needs, args.timeout, args.retries), conns))
        results.sort(key=lambda r: (r["recommendable"], r["score"]), reverse=True)
        result = {"generated_at": int(time.time()), "needs": needs,
                  "connections": results, "from_cache": False}
        # 推荐只给"确实满足目标商软需求"的连接；禁止 fail-open：
        # 若没有任何可推荐连接、但存在因超时未完成验证的连接，宁可留空推荐
        # 并标注"需重试"，也绝不把"可达但无商软"的连接标成推荐去误导用户。
        recommendable = [r for r in results if r.get("recommendable")]
        unverified = [r for r in results if r.get("unverified")]
        if recommendable:
            result["recommended"] = recommendable[0]["name"]
        elif unverified:
            result["recommended"] = None
            result["probe_incomplete"] = True
            result["no_recommend_reason"] = (
                "存在因超时未完成验证的连接（%s），不能断定其不具备目标商软；"
                "暂不给出推荐，请重试探测，不要改而推荐'可达但无商软'的连接。"
                % "、".join(r["name"] for r in unverified))
        else:
            result["recommended"] = None
            result["no_recommend_reason"] = "已验证的所有连接均未检到目标商软，无推荐项（可能需安装）。"
        if cache_path and not result.get("probe_incomplete"):
            # 探测不完整（含未验证连接）的结果不写缓存，下次重新探测。
            try:
                json.dump(result, open(cache_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            except Exception:
                pass
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

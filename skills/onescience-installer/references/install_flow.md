# 安装流程 - 命令模板

远端模板从控制端调用 `task_environment.py run-remote`，从任务配置读取 SSH 信息，再通过 SSH 将命令送到目标服务器。可用单个参数或标准输入传入完整的 Bash 脚本。OneScience bootstrap 默认只执行一条 `pip install \"onescience[{resolved_extra}]\" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai` 命令（extra 按 `{domain}-{accelerator}` 命名规则拼出，如 `earth-dcu`）；仅当 pip 报 `does not provide the extra` 或加速卡无法判定时，才回退下载 wheel 并探测 METADATA 中的 `Provides-Extra` 作为失败兜底。

## 占位符

| 占位符 | 来源 |
|--------|------|
| `{installer_scripts}` | Installer 技能的本地 `scripts/` 绝对路径 |
| `{task_dir}` | 本地任务根目录的绝对路径 |
| `{env_name}` | 创建时取用户指定名称或 `backend_profiles.json.defaults.env_name`。复用时取 `runtime.conda.env_name` |
| `{python_version}` | `backend_profiles.json.defaults.python_version`，当前默认 `3.11` |
| `{wheel_dir}` | （兜底）`workspace_bootstrap_profiles.json.wheel.wheel_dir`，当前默认 `~/onescience_wheels` |
| `{wheel_glob}` | （兜底）`workspace_bootstrap_profiles.json.wheel.wheel_glob`，当前默认 `onescience*.whl` |
| `{download_wheel_command}` | （兜底）`workspace_bootstrap_profiles.json.wheel.download_wheel_command`，仅在 pip 报 extra 不存在时启用 |
| `{resolved_extra}` | 默认按 `workspace_bootstrap_profiles.json.install.extra_naming_convention`（`{domain}-{accelerator}`）拼出，如 `earth-dcu`；bio 仅 dcu，不得拼 `bio-gpu` |
| `{metadata_probe_command}` | （兜底）`workspace_bootstrap_profiles.json.wheel.metadata_probe_command`，仅在 pip 报 extra 不存在时启用 |
| `{wheel_install_command}` | `workspace_bootstrap_profiles.json.wheel.install_command_template`，当前默认 `pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai` |
| `{module_loads}` | 由 `backend_profiles.json.bootstrap.module_sequence` 渲染出的 `module load ... && ...` 命令串 |
| `{python_packages}` | 需要安装或校验的 Python 包列表，渲染为空格分隔参数 |
| `{download_url}` | `hpc_software_profiles.json[].download.url` |
| `{archive_file}` | 下载后的文件名，由 `wget --content-disposition` 自动确定，或从 URL 提取 |
| `{install_dir}` | `hpc_software_profiles.json[].install.default_install_dir` 或用户指定路径 |
| `{verify_command}` | `hpc_software_profiles.json[].verify.command` |
| `{required_modules}` | `hpc_software_profiles.json[].runtime.required_modules`，渲染为 `module load ...` 命令串 |

> `{wheel_dir}`、`{wheel_glob}`、`{download_wheel_command}`、`{resolved_extra}`、`{metadata_probe_command}`、`{wheel_install_command}`、`{module_loads}`、`{python_packages}` 的渲染来源由 `../SKILL.md` 路由到对应工作流后确定。
> `{download_url}`、`{archive_file}`、`{install_dir}`、`{verify_command}`、`{required_modules}` 的渲染来源由 `install-hpc-software.md` 工作流确定。

针对已经绑定的 Conda 环境，安装、探测和验证模板中的激活段使用记录的 `runtime.conda.activate_script`。若记录了 `env_prefix` 且模板需要查验目标环境，按绝对路径查验。创建新环境使用环境名。

## 目录

- `§0` 执行域检测
- `§1` 远端硬件探测
- `§1b` 就地硬件探测
- `§3` DCU 远端安装
- `§3b` DCU 远端当前环境安装
- `§4` DCU 远端验证
- `§4b` DCU 远端当前环境验证
- `§5` GPU 远端安装
- `§5b` GPU 远端当前环境安装
- `§6` GPU 远端验证
- `§6b` GPU 远端当前环境验证
- `§7` DCU 就地安装与验证
- `§7b` DCU 就地当前环境安装与验证
- `§8` GPU 就地安装与验证
- `§8b` GPU 就地当前环境安装与验证
- `§9` 远端 Python 包安装
- `§10` 远端 Python 包验证
- `§11` 本地非容器 Python 包安装
- `§12` 本地非容器 Python 包验证
- `§13` 本地容器内 Python 包安装
- `§14` 本地容器内 Python 包验证
- `§15` 远端 Python 包预检测（Conda 环境）
- `§15b` 远端 Python 包预检测（当前环境）
- `§16` 本地 Python 包预检测（Conda 环境）
- `§17` 当前环境 Python 包预检测
- `§18` 远端当前环境 Python 包安装
- `§19` 远端当前环境 Python 包验证
- `§20` HPC 软件下载（remote_slurm）
- `§21` HPC 软件下载（local_slurm）
- `§22` HPC 软件解压（remote_slurm）
- `§23` HPC 软件解压（local_slurm）
- `§24` HPC 软件验证（remote_slurm）
- `§25` HPC 软件验证（local_slurm）

---

## §0 执行域检测

```bash
hostname && (test -f /.dockerenv && echo IN_CONTAINER=yes || echo IN_CONTAINER=no)
```

---

## 已有 OneScience 环境探测

本地和远端均使用 [目标侧探测及选择流程](task-environment-binding.md#探测与选择)。常规安装发现的入口见 [检测已有 OneScience](detect-existing-onescience.md)。

---

## §1 硬件探测（远端 SSH）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "(test -f ~/.bashrc && source ~/.bashrc || true) && echo === NVIDIA === && (command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi | head -5 || echo nvidia-smi:not_in_PATH) && echo === HIPCC === && (command -v hipcc >/dev/null 2>&1 && hipcc --version | head -2 || echo hipcc:not_found) && echo === TOOLKIT_DIRS === && (ls -d /opt/dtk-* /opt/rocm* /usr/local/cuda* 2>/dev/null | head -5 || echo toolkit_dirs:none) && echo === DEVICES === && (ls -la /dev/kfd 2>/dev/null || echo dev_kfd:none) && echo === MODULES === && (command -v module >/dev/null 2>&1 && module avail 2>&1 | grep -iE \"dtk|sghpc|rocm|cuda\" | head -15 || echo module:not_found_or_no_match)"'
```

---

## §1b 硬件探测（local_slurm）

```bash
bash -lc "(test -f ~/.bashrc && source ~/.bashrc || true) && echo === NVIDIA === && (command -v nvidia-smi >/dev/null 2>&1 && nvidia-smi | head -5 || echo nvidia-smi:not_in_PATH) && echo === HIPCC === && (command -v hipcc >/dev/null 2>&1 && hipcc --version | head -2 || echo hipcc:not_found) && echo === TOOLKIT_DIRS === && (ls -d /opt/dtk-* /opt/rocm* /usr/local/cuda* 2>/dev/null | head -5 || echo toolkit_dirs:none) && echo === DEVICES === && (ls -la /dev/kfd 2>/dev/null || echo dev_kfd:none) && echo === MODULES === && (command -v module >/dev/null 2>&1 && module avail 2>&1 | grep -iE \"dtk|sghpc|rocm|cuda\" | head -15 || echo module:not_found_or_no_match)"
```

---

## §3 DCU 安装（远端 SSH，新建 conda 环境）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && (conda env list | grep -w {env_name} >/dev/null 2>&1 || conda create -n {env_name} python={python_version} -y || (source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda create -n {env_name} python={python_version} -y)) && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"'
```

---

## §3a DCU 安装（远端 SSH，复用已有 conda 环境）

**使用场景**：当 `conda_env_exists=true` 或检测到镜像环境时使用。

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"'
```

---

## §4 DCU 验证（远端 SSH）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip list | grep torch && pip list | grep onescience"'
```

---

## §3b DCU 当前环境安装（远端 SSH，不创建/激活 conda）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && (command -v conda >/dev/null 2>&1 || source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate) && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"'
```

---

## §4b DCU 当前环境验证（远端 SSH，不创建/激活 conda）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && (command -v conda >/dev/null 2>&1 || source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate) && pip list | grep torch && pip list | grep onescience"'
```

---

## §5 GPU 安装（远端 SSH，新建 conda 环境）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && (conda env list | grep -w {env_name} >/dev/null 2>&1 || conda create -n {env_name} python={python_version} -y) && conda activate {env_name} && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"'
```

---

## §5a GPU 安装（远端 SSH，复用已有 conda 环境）

**使用场景**：当 `conda_env_exists=true` 或检测到镜像环境时使用。

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"'
```

---

## §6 GPU 验证（远端 SSH）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && conda activate {env_name} && pip list | grep torch && pip list | grep onescience"'
```

---

## §5b GPU 当前环境安装（远端 SSH，不创建/激活 conda）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"'
```

---

## §6b GPU 当前环境验证（远端 SSH，不创建/激活 conda）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && pip list | grep torch && pip list | grep onescience"'
```

---

## §7 DCU 安装与验证（local_slurm，新建 conda 环境）

**安装：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && (conda env list | grep -w {env_name} >/dev/null 2>&1 || conda create -n {env_name} python={python_version} -y || (source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda create -n {env_name} python={python_version} -y)) && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"
```

**验证：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip list | grep torch && pip list | grep onescience"
```

---

## §7a DCU 安装与验证（local_slurm，复用已有 conda 环境）

**使用场景**：当 `conda_env_exists=true` 或检测到镜像环境时使用。

**安装：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"
```

**验证：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip list | grep torch && pip list | grep onescience"
```

---

## §7b DCU 当前环境安装与验证（local_slurm，不创建/激活 conda）

**安装：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && (command -v conda >/dev/null 2>&1 || source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate) && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"
```

**验证：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load sghpcdas/25.6 && module load sghpc-mpi-gcc/26.3 && (command -v conda >/dev/null 2>&1 || source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate) && pip list | grep torch && pip list | grep onescience"
```

---

## §8 GPU 安装与验证（local_slurm，新建 conda 环境）

**安装：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && (conda env list | grep -w {env_name} >/dev/null 2>&1 || conda create -n {env_name} python={python_version} -y) && conda activate {env_name} && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"
```

**验证：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && conda activate {env_name} && pip list | grep torch && pip list | grep onescience"
```

---

## §8a GPU 安装与验证（local_slurm，复用已有 conda 环境）

**使用场景**：当 `conda_env_exists=true` 或检测到镜像环境时使用。

**安装：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && conda activate {env_name} && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"
```

**验证：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && conda activate {env_name} && pip list | grep torch && pip list | grep onescience"
```

---

## §8b GPU 当前环境安装与验证（local_slurm，不创建/激活 conda）

**安装：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && pip install "onescience[{resolved_extra}]" -i http://mirrors.onescience.ai:3141/pypi/simple/ --trusted-host mirrors.onescience.ai"
```

**验证：**

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && module load cuda/12.1 && module load gcc/11.2 && pip list | grep torch && pip list | grep onescience"
```

---

## §9 远端 Python 包安装

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install {python_packages}"'
```

---

## §10 远端 Python 包验证

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip show {python_packages}"'
```

---

## §11 本地非容器 Python 包安装

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip install {python_packages}"
```

---

## §12 本地非容器 Python 包验证

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip show {python_packages}"
```

---

## §13 本地容器内 Python 包安装

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && pip install {python_packages}"
```

---

## §14 本地容器内 Python 包验证

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && pip show {python_packages}"
```

---

## §15 远端 Python 包预检测（Conda 环境）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip show {python_packages}"'
```

---

## §15b 远端 Python 包预检测（当前环境）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && pip show {python_packages}"'
```

---

## §16 本地 Python 包预检测（Conda 环境）

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && { conda activate {env_name} || { source /work2/share/sghpc_sdk/Linux_x86_64/25.6/das/conda/bin/activate && conda activate {env_name}; }; } && pip show {python_packages}"
```

---

## §17 当前环境 Python 包预检测

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && pip show {python_packages}"
```

---

## §18 远端当前环境 Python 包安装

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && pip install {python_packages}"'
```

---

## §19 远端当前环境 Python 包验证

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && {module_loads} && pip show {python_packages}"'
```

---

## §20 HPC 软件下载（远端 SSH）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && mkdir -p {install_dir} && cd {install_dir} && wget --content-disposition \"{download_url}\""'
```

---

## §21 HPC 软件下载（local_slurm）

```bash
bash -lc "set -o pipefail && mkdir -p {install_dir} && cd {install_dir} && wget --content-disposition \"{download_url}\""
```

---

## §22 HPC 软件解压（远端 SSH）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && mkdir -p {install_dir} && cd {install_dir} && tar -xzf {archive_file} -C {install_dir} --strip-components=1"'
```

---

## §23 HPC 软件解压（local_slurm）

```bash
bash -lc "set -o pipefail && mkdir -p {install_dir} && cd {install_dir} && tar -xzf {archive_file} -C {install_dir} --strip-components=1"
```

---

## §24 HPC 软件验证（远端 SSH）

```bash
python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && export PATH={install_dir}/bin:\$PATH && export LD_LIBRARY_PATH={install_dir}/lib64:\$LD_LIBRARY_PATH && {verify_command}"'
```

---

## §25 HPC 软件验证（local_slurm）

```bash
bash -lc "set -o pipefail && (test -f ~/.bashrc && source ~/.bashrc || true) && export PATH={install_dir}/bin:\$PATH && export LD_LIBRARY_PATH={install_dir}/lib64:\$LD_LIBRARY_PATH && {verify_command}"
```

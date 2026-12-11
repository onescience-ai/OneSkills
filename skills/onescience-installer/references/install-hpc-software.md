# 工作流 - 安装 HPC 软件

每次 `install_intent=hpc_software` 的安装任务都先读取本工作流。读取本文件前，`SKILL.md` 中的运行站点门禁必须已经通过；远程安装命令统一使用 `install_flow.md` 中的 SSH 入口。

## 按原语准备任务目录内的软件

编排 handoff 含 `inputs.install_intent=hpc_software` 和 `inputs.hpc_software_resource` 时，使用本节完成安装并返回结果。下文的静态 profile 流程用于独立安装。

1. 核对原语条目的 `name`、`type=hpc_software_primitive` 和 `content` 与任务匹配，从 `content` 取得归档、构建版本、可执行入口、依赖、环境初始化和安装指引。按 Runsite 回执核对构建和目标站点。需要补充知识时，说明缺项并交编排器通过原语回执补齐。
2. 在目标的任务运行目录使用 `.onescience/software/<软件名>/<构建版本>/`。本地沿用任务根，远端沿用绑定的 `execution_target.remote_work_dir` 并使用 `task_environment.py run-remote`。核对安装路径和可执行文件实际解析到任务目录内。已有同一站点和构建的校验回执时，复核入口和环境初始化后复用该目录内的副本。
3. 缺少可用副本时，按原语的安装指引从已授权的来源下载并解压。原语使用站点提供的变量（如 `PACKAGE_URL`）时，从已授权的执行环境解析，回执只记录来源标识。下载到任务目录内的临时位置，校验发布方提供的校验值（如有），确认归档及链接不会写出目标目录，再解压和验证入口。验证成功后发布到最终目录并记录实际 SHA-256。重试沿用已验证的副本，避免覆盖有效安装。
4. 在 Installer 可用的目标执行环境核对入口、构建和原语所列的环境要求。存在需在计算节点确认的条件时，列入 `next_action` 并交编排器续接预检。通过 `execution_result` 返回 `install_result` 产物引用，包含软件名、版本、来源标识、归档校验值、`target_identity`、安装目录、可执行路径、环境初始化方式及 `install_state` 和 `verify_state`。下载源不可用、授权缺失或构建不兼容时，给出具体缺项与恢复位置。

### 按 VASP 原语使用 curl 安装的示例

假设原语回执给出了 `dcu-vasp642-25Aug2026-dtk2604-all.tar.gz`，且 Runsite 已确认目标与该 DCU 构建匹配。Installer 在目标任务运行目录中执行以下命令，`PACKAGE_URL` 由授权渠道提供。远端任务沿用已绑定的 SSH 通道。

```bash
(
  set -eu
  : "${PACKAGE_URL:?请由授权渠道提供 VASP 软件包地址}"
  download_dir="$PWD/.onescience/software/vasp/.downloads"
  archive="$download_dir/dcu-vasp642-25Aug2026-dtk2604-all.tar.gz"

  mkdir -p -- "$download_dir"
  curl -f -C - -o "$archive" -- "$PACKAGE_URL"
  tar -tzf "$archive"
)
```

`-C -` 使用已有的部分下载继续传输。已有完整归档时可直接进入校验。按上面的安装流程核对发布方校验值以及归档路径和链接，再用 `tar -xzf` 解压到任务目录内的临时目录。以归档实际顶层目录为准，核对其中的 `env.sh` 和可执行的 `bin/vasp_std`，再将验证过的目录发布到 `.onescience/software/vasp/dcu-vasp642-25Aug2026-dtk2604-all/`。Installer 将该目录下的 `bin/vasp_std` 绝对路径和环境初始化方式写入安装回执，供 Runtime 预检使用。

## 前置条件

- 已完成 discover 阶段的意图识别与软件匹配
- `onescience.json` 中的 `run_site` 和 `ssh`（remote 模式）已就绪
- 已从 `assets/hpc_software_profiles.json` 匹配到目标软件的 profile

## 步骤

### 1. 加载软件 profile

重新读取 `assets/hpc_software_profiles.json`，确认目标软件已匹配。若存在多个候选或匹配失败，只向用户确认目标软件名。

### 2. 确认安装目录

- 默认安装目录：`profile.install.default_install_dir`（如 `~/hpc_software/gromacs`）
- 向用户确认或允许用户指定自定义路径
- 若目标路径已存在且包含有效安装（存在 `bin/` 子目录且二进制文件可执行），询问用户：
  - **跳过安装**：直接进入验证步骤
  - **覆盖安装**：清空目录后重新下载解压
  - **更换路径**：指定新的安装目录

### 3. 确认 run_site 与渲染通道

从 `onescience.json` 获取：
- `run_site`：`local` 或 `remote`
- `remote` 时获取 `ssh` 信息（`host/hostname`、`port`、`user`、`identity_file`）

根据 `run_site` 选择 `install_flow.md` 中的对应模板：
- `remote` → `§20`（下载 remote）、`§22`（解压 remote）、`§24`（验证 remote）
- `local` → `§21`（下载 local）、`§23`（解压 local）、`§25`（验证 local）

### 4. precheck（环境预检）

安装前检查远端服务器环境：

1. **wget 可用性检查**：
   ```bash
   python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- "command -v wget >/dev/null 2>&1 && echo wget:available || echo wget:not_found"
   ```
2. **磁盘空间检查**（目标分区可用空间 > 10GB）：
   ```bash
   python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- "df -h \$(dirname {install_dir}) 2>/dev/null || df -h ~"
   ```
3. **必要 module 检查**（若 profile 定义了 `required_modules`）：
   ```bash
   python3 "{installer_scripts}/task_environment.py" run-remote --task-dir "{task_dir}" -- 'bash -lc "command -v module >/dev/null 2>&1 && module avail 2>&1 | grep -E \"{required_modules_pattern}\" || echo module:not_found"'
   ```

若 wget 不可用，阻塞安装并提示用户。若磁盘不足，警告用户。若 module 不可用，警告但不阻塞（可在验证阶段再检测）。

### 5. 执行下载

渲染 `install_flow.md` 中对应 run_site 的下载模板：

- 占位符填充：
  - `{install_dir}`：用户确认的安装目录
  - `{download_url}`：`profile.download.url`
  - `{installer_scripts}` 和 `{task_dir}` 按 `install_flow.md` 取值

下载完成后：
- 确认 `{install_dir}` 下存在 `.tar.gz` 文件
- 从输出中提取下载得到的文件名作为 `{archive_file}`

### 6. 执行解压

渲染 `install_flow.md` 中对应 run_site 的解压模板：

- 占位符填充：
  - `{install_dir}`：同下载目录
  - `{archive_file}`：上一步提取的文件名

解压完成后验证目录结构：
- 检查 `{install_dir}/bin/` 是否存在
- 检查 `{install_dir}/lib64/` 或 `{install_dir}/lib/` 是否存在

### 7. 执行验证

渲染 `install_flow.md` 中对应 run_site 的验证模板：

- 占位符填充：
  - `{verify_command}`：`profile.verify.command`
  - `{install_dir}`：安装目录

验证通过标准：命令输出符合 `profile.verify.pass_criteria` 的描述。

### 8. 环境配置提示

安装验证通过后，向用户输出环境配置指引，例如：

```bash
# 请将以下内容添加到 ~/.bashrc 中以持久化环境配置：
export PATH={install_dir}/bin:$PATH
export LD_LIBRARY_PATH={install_dir}/lib64:$LD_LIBRARY_PATH
```

> **注意**：installer 不自动修改用户的 `~/.bashrc`。仅输出配置提示，由用户自行决定是否持久化。

### 9. 可选冒烟测试

若 profile 定义了 `test_example`，询问用户是否运行冒烟测试：

- 冒烟测试命令来自 `profile.test_example.commands`
- 测试在已配置环境变量的 shell 中执行
- 测试结果仅作为参考，不影响安装成功判定

### 10. 返回结果

安装完成后返回安装摘要：
- 软件名与版本
- 安装路径
- 验证结果
- 环境配置命令
- 上游 handoff 信息（若有）

## 路由判定

任务已采用 Apptainer 或明确要求容器时，记录镜像标识和绑定路径，在目标节点按版本与后端核对 `--nv` 或 `--rocm` 及设备和库可见性。技术栈为 DTK 时用站点已验证的配置。Spack 用于已采用的环境或明确的 HPC 编译依赖，核对编译器、MPI 和 lock 与实际入口的一致性。 [Apptainer GPU](https://apptainer.org/docs/user/latest/gpu.html) · [Spack Environments](https://spack.readthedocs.io/en/latest/environments.html)

| 状态 | 操作 |
|------|------|
| 执行位置未知或远端 SSH 配置缺失 | 读取 `runsite-handoff.md` |
| 软件已安装（目录存在且二进制可执行） | 询问跳过/覆盖/更换路径 |
| wget 不可用 | 阻塞安装，提示用户 |
| 磁盘空间不足（< 1GB） | 阻塞安装，警告用户 |
| module 不可用 | 警告但不阻塞 |

## 输出契约

阶段汇报和最终输出至少包含：

- `software_name`：软件 display_name
- `software_version`：安装版本
- `install_dir`：安装目录
- `download_state`：success / failed / skipped
- `extract_state`：success / failed / skipped
- `verify_state`：success / failed
- `install_state`：success / failed / partial
- `next_action`：后续建议

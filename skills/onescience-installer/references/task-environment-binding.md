# 任务级运行环境

编排器在 Runsite 首次确认或更换目标后以 `installer_reason=task_environment_binding` 派发。使用回执的 `config_path` 和 `execution_target`。先确定运行环境，入口和输入齐备后按常规流程检查业务预检项。

## 探测与选择

读取任务目录的 `.onescience/runsite_result.json`，加载当前目标的模块和环境变量。本地目标在本地执行 `probe`。远端由控制端调用 `probe-remote`，通过任务配置中的 SSH 连接将探测脚本送到目标服务器。需要先加载模块或设置变量时，将对应 Bash 命令传入 `--setup`。

```sh
python3 scripts/task_environment.py probe --site-config-sha256 <Runsite-config_sha256>
```

```bash
python3 scripts/task_environment.py probe-remote --task-dir <任务根> --site-config-sha256 <Runsite-config_sha256>
```

用户明确指定环境时传 `--require-env <名称或绝对路径>`。复用适用的已有绑定时优先用其绝对路径验证。自动发现使用 `conda env list --json` 枚举路径，以各环境的 Python 读取 `onescience` 和 `torch` 的安装记录。两个包均已安装即可通过，因此登录节点缺少 `libgalaxyhip.so.5` 或 `libmsgpackc.so.2` 仍可选择该环境。用 `--import` 显式指定的其他业务依赖按原流程验证导入。

`--prefer` 只调整候选顺序。按目标进程 UID 和实际环境目录所有者判断归属。当前账号有候选时优先使用该账号的环境，唯一候选可直接使用。当前账号没有候选时可直接使用唯一可用的共享环境。

- `status=needs_selection` 且 `next_action=choose_conda_environment` 时，使用宿主的单选工具弹窗。用每项的 `env_name` 和 `env_prefix` 展示选项，仅展示回执中的当前账号候选。宿主缺少单选工具时列出同一候选，请用户按路径选择。
- `next_action=ask_conda_prefix` 时，当前账号无可用环境且有多个共享候选。通过文本请用户指定环境绝对路径。
- 无交互模式下回传待选状态与候选，由调用方通过 `inputs.selected_conda_prefix` 提供路径。收到路径后保留原 Runsite 与依赖参数，加 `--require-env <绝对路径>` 重跑探测。弹窗返回的路径应与已展示的候选一致。选定环境失效时重新探测候选或报告复验错误。

## 安装与绑定

自动探测为 `missing` 时，在现有安装授权范围内创建用户空间环境并走 OneScience bootstrap。GPU/DCU 使用对应的 [Conda 安装分支](install-onescience-conda.md)。CPU 目标按 OneScience 包元数据与任务依赖选择 CPU 兼容的依赖来源。发布包仅提供 GPU/DCU extras 时，先安装与包版本兼容的 CPU 版 PyTorch，再用已配置的 OneScience 包源安装基础发行包及业务依赖。该路径属于 CPU bootstrap。探测为 `failed` 时先核查目标环境或站点运行库。修复或安装后重跑探测。

将成功探测的 JSON 保存到任务目录，再由控制端执行写回。

```sh
python3 scripts/task_environment.py bind --task-dir <任务根> --probe-report <成功探测JSON>
```

脚本核验原 Runsite 请求、回执和配置，增量写回 `runtime.conda`，回读后返回 `binding`。编排器将其登记到 Task State。成功 Installer 回执保存在 `.onescience/environment/installer_result.json`。

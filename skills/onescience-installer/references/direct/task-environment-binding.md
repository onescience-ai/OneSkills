# 任务级运行环境

编排器在 Runsite 首次确认或更换目标后以 `installer_reason=task_environment_binding` 派发。使用回执的 `config_path` 和 `execution_target`。先确定运行环境，入口和输入齐备后按常规流程检查业务预检项。

## 探测与选择

读取任务目录的 `.onescience/runsite_result.json`，加载当前目标的模块和环境变量。本地目标在本地执行 `probe`。远端由控制端调用 `probe-remote`，通过任务配置中的 SSH 连接将探测脚本送到目标服务器。需要先加载模块或设置变量时，将对应 Bash 命令传入 `--setup`。

```sh
python3 scripts/task_environment.py probe --site-config-sha256 <Runsite-config_sha256> --include-current
```

```bash
python3 scripts/task_environment.py probe-remote --task-dir <任务根> --site-config-sha256 <Runsite-config_sha256> --include-current
```

用户明确指定环境时传 `--require-env <名称或绝对路径>`。已有有效绑定时，先按其绝对路径复验。自动发现合并目标侧 `conda env list --json`、已激活的 `CONDA_PREFIX` 和站点已提供的共享环境目录（可重复传入 `--envs-dir <目标侧绝对目录>`），按真实路径去重后逐一探测。使用每个环境自己的 Python 核对 `onescience` 和 `torch` 的安装记录，登录节点上的框架动态库缺失不会单独淘汰候选。

使用 `--import` 检查已知的其他业务依赖。Slurm 登录节点上，只有目标站点确认属于计算节点的共享库可以通过 `--defer-login-library <精确库名>` 延后。结果的 `probe.deferred_imports` 记录受影响的模块与缺库，交给预检续查。普通缺包和其他导入错误仍作为探测失败。已加载 module 的当前非 Conda Python 也可验证，所有 Conda 候选均未通过时才复用它。

`--prefer` 只调整候选顺序。按目标进程 UID 和实际环境目录所有者判断归属。当前账号有合格候选时只使用该组，当前账号没有合格候选时使用通过检查的共享环境。两组都按相同规则选择，一个直接复用，多个返回待选。

- `status=needs_selection` 且 `next_action=choose_conda_environment` 时，使用宿主的单选工具弹窗。仅展示回执中的候选，用每项的 `env_name` 和 `env_prefix` 区分同名环境。宿主缺少单选工具时列出同一候选，请用户按路径选择。
- 无交互模式下回传待选状态与候选，由调用方通过 `inputs.selected_conda_prefix` 提供路径。收到路径后保留原 Runsite 与依赖参数，加 `--require-env <绝对路径>` 重跑探测。弹窗返回的路径应与已展示的候选一致。选定环境失效时重新探测候选或报告复验错误。

## 安装与绑定

自动探测为 `missing` 时，在现有安装授权范围内创建用户空间环境并走 OneScience bootstrap。GPU/DCU 使用对应的 [Conda 安装分支](install-onescience-conda.md)。CPU 目标按 OneScience 包元数据与任务依赖选择 CPU 兼容的依赖来源。发布包仅提供 GPU/DCU extras 时，先安装与包版本兼容的 CPU 版 PyTorch，再用已配置的 OneScience 包源安装基础发行包及业务依赖。该路径属于 CPU bootstrap。探测为 `failed` 时先核查目标环境或站点运行库。修复或安装后重跑探测。

将成功探测的 JSON 保存到任务目录，再由控制端执行写回。

```sh
python3 scripts/task_environment.py bind --task-dir <任务根> --probe-report <成功探测JSON>
```

脚本核验原 Runsite 请求、回执和配置，将所选 Conda 的 `env_name`、`env_prefix` 和按绝对路径激活的 `activate_script` 增量写回任务 `.onescience/onescience.json` 的 `runtime.conda`。复用非 Conda Python 时记录 `enabled=false` 与 `python_executable`。回读校验后返回 `binding`，由编排器登记到 Task State。成功 Installer 回执保存在 `.onescience/environment/installer_result.json`。

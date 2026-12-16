---
name: onescience-installer
description: OneScience 环境安装技能。用于根据 onescience.json 安装或验证 OneScience、创建或复用 conda 环境、检测已有 onescience 包、安装 Python 包及 HPC 科学计算软件。缺少必要站点配置时回传依赖，由编排器派发站点补齐并续接安装。
type: executor
capabilities:
  owns:
    - 环境安装
    - 环境验证
    - conda环境创建
    - Python包安装
    - HPC科学计算软件安装
  not_owns:
    - 代码生成
    - 任务提交
    - 训练
    - 推理
  inputs:
    - onescience.json
    - env_gap
    - install_profile
    - hpc_software_resource
    - package_url
  outputs:
    - install_result
    - env_status
  downstream:
    - onescience-runsite
  prereq:
    - onescience.json存在或可创建
  intent_aspects:
    - environment_setup
    - environment_repair
  operation_types:
    - install
    - diagnose
  artifact_types:
    - config
    - log
  domains:
    - general
  trigger_keywords:
    - 安装
    - 环境配置
    - conda
    - 依赖
    - 修复环境
---

## 输入获取方式

本技能支持两种输入方式：

1. **上下文 handoff**（默认）：从调用方传入的 `step_handoff` 获取任务信息。
2. **文件 handoff**（autonomous_mode）：读取调用方绑定的本次交接文件，完成后原子写回对应回执。

已有任务沿已绑定的交接路径恢复。未指定文件交接时使用上下文 handoff。

文件交接格式参见 `skills/onescience-orchestrator/references/file_handoff_contract.md`。

# OneScience Installer

收到已验证的 Runsite 回执后，通过 `config_path` 读取任务配置，在绑定目标上探测、复用或补齐环境，并按环境模式写回。Runsite 返回 `partial` 时由编排器续接选站。站点切换后重新验证新目标。

## 任务环境检查的职责边界

受派检查任务执行环境时，Installer 在目标站点的职责限于检查、复用或安装 Conda 环境，在符合条件的 Conda 环境中安装 Python 包，以及安装 HPC 软件。远端任务通过已绑定的连接在目标站点检查。环境可用时直接复用，缺失时按已有授权安装并复验，随后返回环境结果。

计算节点设备验证、独立预检作业和已有作业的处理都交回调用方。Installer 禁止申请计算节点、提交或取消 Slurm 作业，以及运行训练脚本。此约束适用于所有环境检查分支，包含参考文档中的预检流程。

## 主流程

先按下文识别安装意图。收到 `inputs.install_intent=hpc_software`，或用户明确要求安装具名 HPC 软件时，直接进入 [HPC 软件安装](references/hpc/install-hpc-software.md)。本地使用任务指定的站点与目录，远端使用任务绑定的 SSH。纯 HPC 安装只解析站点和安装路径，跳过 Python Base 和 Conda 发现。 [运行站点交接](references/runsite-handoff.md)

OneScience 和 Python 包安装按 Runsite 绑定的 `runtime.environment.mode` 路由。默认 `overlay`，在选定 Base + Overlay 中先用 [检测与预检](references/overlay/environment.md) 核对业务依赖，确认缺包后进入 [个人 Overlay 安装工作流](references/overlay/install-overlay.md)。显式选择 `direct` 时继续下文。

在已确认的本地 Slurm 登录节点，两个 Base 的 Overlay 导入检查均豁免缺失的 `libmsgpackc.so.2` 和 `libgalaxyhip.so.5`。仅记录 `probe.exempted_imports`，不据此补装、设置延迟检查或要求计算节点复验。

1. 从 handoff 获取任务目录与本次操作的执行位置。远程操作读取 `<任务目录>/.onescience/onescience.json` 的 `runtime.ssh`。本地操作沿用站点配置。
2. 所有远程分支通过 `scripts/task_environment.py run-remote --task-dir <任务目录>` 执行。任务配置不存在、SSH 字段不完整或连接待修正时，按 [运行站点交接](references/runsite-handoff.md) 请求 Runsite。收到回执后重读同一文件并恢复原步骤。
3. 首次或换目标后的 `installer_reason=task_environment_binding` 按任务级运行环境完成发现、按需安装及配置写回。其他直接安装读取 `references/direct/discover-route.md`，识别安装领域、Python 包列表、`runtime.conda` 状态和目标环境路径。 [任务级运行环境](references/direct/task-environment-binding.md)
4. 根据“意图 + 环境路径 + conda 状态”读取对应分支文件，并且只读取命中的分支文件。
5. 需要渲染探测、下载、安装、验证命令时，读取 `./references/direct/install_flow.md`。
6. OneScience 自身按 bootstrap 处理。CPU 目标使用[任务级运行环境](references/direct/task-environment-binding.md)的 CPU 路径。GPU/DCU 按 `workspace_bootstrap_profiles.json.install.extra_naming_convention` 选择 `{domain}-{accelerator}` extra，并使用指定镜像安装。pip 报 `does not provide the extra` 或设备类型待确认时，按 profile 探测 wheel 的 `Provides-Extra`。bio extra 当前支持 DCU。探测 wheel 仅用于读取元数据。
7. 检测成功、安装成功且验证成功后，按 `references/direct/writeback-conda-state.md` 写回 `onescience.json.runtime.conda`。
8. 完成所选分支并返回正式结果。当前任务带有上游 handoff / resume 信息时，交回调用方续接。没有明确调用方时，交回 `onescience-orchestrator` 规划后续任务。后续执行方由调用方或 `onescience-orchestrator` 决定。

## 必要资产

- `./assets/backend_profiles.json`：环境名、Python 版本、module 顺序、verify 口径。
- `./assets/workspace_bootstrap_profiles.json`：OneScience 一条 pip 命令安装入口（extra 命名规则与已知 extras）与失败兜底的 wheel 探测配置。
- `./assets/install_domains.json`：`earth/cfd/bio/matchem/all` 到领域意图的映射。
- `./assets/hpc_software_profiles.json` 提供既有 HPC 安装目录、验证配置和兼容包源。支持原语的软件按构建交接默认包地址。
- `./assets/conda_env.example.json`：成功写回格式示例。

直接安装的环境信息写入 `onescience.json.runtime.conda`。Overlay 按其工作流写入 `runtime.overlay`。HPC 安装通过 `install_result` 交付安装路径和验证结果。

## 意图识别流程

1. 用户要求“安装 OneScience 环境”“安装 earth/cfd/bio/matchem/all 环境”“安装 onescience 包”“初始化 OneScience 环境”时，设为 `install_intent=bootstrap`。`onescience` 包名大小写不敏感，命中后永远按 bootstrap 处理。
2. 用户要求“安装 Python 包”“安装 pip 包”“补装依赖”“安装某个包到 OneScience 环境”时，设为 `install_intent=python_packages`；但包名列表里若包含 `onescience`，必须拆分并将 `onescience` 路由到 `install_intent=bootstrap`，其余普通 Python 包才允许继续走 pip 分支。
3. 用户要求安装 VASP、GROMACS、LAMMPS 或其他 HPC 科学计算软件时，设为 `install_intent=hpc_software`，按软件名从原语或兼容 profile 选择构建。 [HPC 安装流程](references/hpc/install-hpc-software.md)
4. 用户没有明确意图时，先询问要安装 OneScience 环境、安装 Python 包还是安装 HPC 软件；不要在意图未知时进入安装分支。
5. **若上游调用方传入 `installer_reason=workspace_model_path_detected`**：conda 环境已就绪，跳过环境检测与安装步骤，直接路由到 `./references/direct/workspace-model-path-discovery.md` 完成模型路径探测与写回。这是 runtime 的轻量委托，不涉及 conda 创建或 pip 安装。
6. **若上游调用方传入 `installer_reason=preflight_validation`**：进入纯环境就绪验证模式，读取 `./references/direct/preflight-validation.md` 执行完整的环境预检。此模式不做任何安装操作；若预检发现环境缺失，再按失败分类路由到对应安装分支。此模式是 orchestrator 和 runtime 的环境前置检测的统一入口，实现环境检测职责从 orchestrator/runtime 向 installer 的完整迁移。
7. `install_intent=bootstrap` 必须解析安装领域；无法从请求映射到 `install_domains.json` 时，询问用户安装哪个领域或是否安装 `all`。
8. `install_intent=python_packages` 必须解析包名列表；缺少包名时只询问包名。
9. **autonomous_mode** 下意图不明确时：若 `install_intent` 无法自动判定且 `autonomous_mode: true`，使用默认安全策略（不安装新环境、不覆盖已有配置），并返回 `status: blocked` 告知原因，而非向用户提问。

## 分支映射

| 前置状态 / 用户意图                                 | 必读工作流 |
|---------------------------------------------|---|
| 缺少 `run_site` 或远程操作缺少可用的 SSH 配置              | `./references/runsite-handoff.md` |
| 进入安装后的通用发现、意图识别、路径判定                        | `./references/direct/discover-route.md` |
| `runtime.conda` 缺失，需要先判断目标环境是否已有 OneScience 包 | `./references/direct/detect-existing-onescience.md` |
| 意图是安装 OneScience，且目标路径是创建或复用 Conda 环境       | `./references/direct/install-onescience-conda.md` |
| 意图是安装 OneScience，且目标路径是当前环境                 | `./references/direct/install-onescience-current.md` |
| 意图是安装 Python 包，且目标路径是 Conda 环境              | `./references/direct/install-python-packages-conda.md` |
| 意图是安装 Python 包，且目标路径是当前环境                   | `./references/direct/install-python-packages-current.md` |
| 意图是安装 HPC 科学计算软件                            | `./references/hpc/install-hpc-software.md` |
| 检测成功、安装成功并验证成功后需要写回 `onescience.json.runtime.conda` | `./references/direct/writeback-conda-state.md` |
| 环境就绪后需要自动探测 workspace 模型与数据集路径 | `./references/direct/workspace-model-path-discovery.md` |
| 上游委托 `installer_reason=workspace_model_path_detected`（纯路径发现） | `./references/direct/workspace-model-path-discovery.md`，无需走 conda 检测/安装分支 |
| `installer_reason=preflight_validation`（纯环境就绪预检，不安装） | `./references/direct/preflight-validation.md` |
| `installer_reason=task_environment_binding`（首次或换目标后的 Conda 环境绑定） | `./references/direct/task-environment-binding.md` |

## 硬门禁

- 环境检测阶段（`detect-existing-onescience.md`）：可直接执行检测命令，不需要用户确认；检测完成后只报告结果，不得自动创建环境或安装包。
- 创建 Conda 环境、安装 OneScience、安装 Python 包前：必须获得用户明确同意。
  - **autonomous_mode 例外**：自动补装依据已验证目标环境的探测回执，沿用绑定的环境模式和既有授权。`autonomous_mode: true` 时可自动补齐确认的缺项并复验。显式安装请求沿已授权的安装分支。安装失败应返回原因，覆盖已有 Conda 环境等不可逆操作仍需独立授权。
- 远程环境探测、软件安装、包安装、安装验证、环境预检和远程路径探测一律通过 SSH 在配置的目标服务器上执行。禁止使用 SCNet MCP、`scnet-chat`、队列提交或本地 shell 执行这些操作，包括作为回退。业务作业的 `access_mode` 用于作业执行。
- `onescience` 始终由 bootstrap 分支安装。GPU/DCU 按对应 extra 安装，探测规则见上文。没有适用 CPU extra 时，按[任务级运行环境](references/direct/task-environment-binding.md)选择 CPU 兼容的依赖与基础发行包。
- `direct` 模式下 `runtime.conda` 缺失时先走 `detect-existing-onescience.md`。逐一探测目标侧可见的 Conda 环境，以 `onescience` 和 `torch` 的安装记录及交接的业务依赖为据。当前账号无合格候选时选可访问的共享环境。被选中的候选组只有一个时直接复用，多个时由宿主发起单选。复验后将环境名称、绝对路径和激活命令写回任务 `onescience.json` 的 `runtime.conda`。确认无可用环境后按授权进入安装分支。
  - **autonomous_mode 例外**：当 `autonomous_mode: true` 且 `runtime.conda` 缺失、目标环境无 `onescience` 时，自动创建 conda 环境并安装 onescience（使用 `install_domains.json` 中与任务领域匹配的默认 extra），不向用户提问。
- 已有 `runtime.conda.enabled=true` 时，后续 Conda 路径必须使用记录的 `env_name` 和 `activate_script`。
- 已有 `runtime.conda.enabled=false` 时，默认按当前环境路径处理；除非用户明确同意，否则不要创建 Conda 环境。
- 安装失败或验证失败时，不要写入成功状态。
- 独立 HPC 软件安装前确认安装目录及用户同意。按原语在任务目录内准备软件时沿用上游已绑定的目录和安装授权，授权有缺口时交回编排器。

## 输出契约

阶段汇报和最终输出至少包含：

- `run_site`
- `workflow`
- `install_intent`
- `install_state`
- `verify_state`
- `conda_writeback`（仅 `bootstrap` 和 `python_packages` 路径）
- `software_name`（仅 `hpc_software` 路径）
- `software_version`（仅 `hpc_software` 路径）
- `install_dir`（仅 `hpc_software` 路径）
- `next_action`
- `resume_target`
- `resume_phase`

## 训练与监控就绪状态

训练预检保持业务必需依赖、模型、数据和设备门禁。监控后端按监控任务卡选择：OneScience 优先，组件不可用时使用原生 TensorBoard；两个后端都不可用才单列 unavailable/warnings。平台身份和采集连接单独诊断，不通过更换 writer 绕过。禁止安装时不自动补包，原生已有依赖仍可使用；监控失败不改变训练 readiness、退出码或触发重训。

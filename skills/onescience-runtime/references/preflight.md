# Preflight

在 discover 已经派生出 `execution_channel` 后，读取本文件。

preflight 是提交新作业前的门禁。Runtime 核对编排器绑定的环境预检回执，缺失时返回 Installer 依赖建议，由编排器派发。收到适用的 `preflight_result.status=passed` 后才进入 execute；已存在作业按原记录查询，不重做提交。

受管作业的已采纳步骤、开发契约或执行请求指定 `accelerator_kind` 时，提交前验证相同任务的 Runsite 配置与目标设备。提交规格的 `preflight_receipt: {path, sha256}` 指向 Installer 的完整回执。回执的 `environment_evidence` 提供 Runsite 的 `config_sha256`、`target_identity` 和已验 `accelerator_kind`。直接运行需要设备可访问性通过。延后验证使用已绑定的执行守卫。提交、推理或核验入口使用同一已验证的解释器和环境初始化。

## 1. 组装 Preflight 上下文

1. 重新读取Runsite 回执 `config_path` 绑定的任务配置。
   Slurm 作业按 [作业资源解析](job-resource-resolution.md) 调用 `resolve_job_resources.py` 得到 `job_cluster`，连同训练契约、需求、用户限制、Runsite 的 `target_identity`、目标事实和远端输入清单交 Installer。冲突或缺项先解决，`pending_checks` 不能当就绪；本次覆盖不写回配置。
2. 保留 discover 产出的：
   - `execution_channel`
   - `semantic_environment_hints`
   - `submission_target_candidates`
3. 收集需要传递给 installer 的上下文：
   - `execution_channel`
   - `runtime.environment.mode` 和对应的环境绑定。`direct` 使用 `runtime.conda`，`overlay` 使用已验证的 `runtime.overlay`
   - `runtime.target`（硬件类型）
   - `runtime.script.work_dir` / `runtime.script.code_path`
   - 入口脚本路径
   - 业务依赖列表（如有）

具名 HPC 软件是任务的执行入口时，业务依赖包含实际可执行路径、环境初始化方式及适用的 `install_result` 引用。沿用本次站点与作业资源核对预检回执，复用安装时也核对回执对该入口和环境的适用性。

带 `hpc_runtime_required` 的单节点 Slurm 入口按[具名 HPC 软件的运行库准备与节点验收](../../onescience-installer/references/hpc/isolated-runtime.md)检查构建指定的库和设备。正式作业核对节点验收回执与本次安装、资源和文件权限绑定。

## 2. 委托 Installer 执行环境就绪预检

以 `installer_reason=preflight_validation` 整理下列输入与 preflight 恢复位置，交编排器正式派发 Installer，不自行调用技能：

- 传入 `execution_context`（`run_site`、`execution_mode`、`access_mode`、`execution_channel`）
- 传入 `transport_context`（`runtime.ssh.work_dir` / `runtime.scnet.work_dir` 等）
- 传入入口脚本路径和业务依赖列表
- 传入选站使用的 `resource_requirements`。本地直跑按目标进程核验资源，Slurm 按作业目标核验。
- 无需向用户二次确认

Installer 按 [直接安装预检](../../onescience-installer/references/direct/preflight-validation.md)或[个人 Overlay 预检](../../onescience-installer/references/overlay/environment.md)执行环境就绪检查。

- 对新版 Runsite 回执，在 `environment_evidence` 写入当前的 `config_sha256`、`target_identity`、`environment_selection_sha256` 及 `environment_sha256`。后者取 Installer 绑定的 `conda_sha256` 或 `overlay_sha256`，Overlay 同时保留 `overlay_sha256`。
- 环境重新安装、补包或切换后，重新获取 Installer 回执并执行验证。以下为通用预检项。
- Conda 配置校验
- Python 解释器检查
- onescience / torch 及业务依赖导入检查
- CUDA 扩展可用性检查
- 入口脚本语法检查
- 环境依赖一致性检查
- GPU 可访问性与显存预算估算
- 数据文件存在性检查
- 通道级必检项
- SLURM 通道登录节点 vs 计算节点环境区分

## 3. 处理 Installer 返回结果

Installer 返回 `preflight_result`。遇到 `installer_ssh_config_missing` 或 `installer_ssh_connection_failed` 时，将 `purpose=installer_ssh` 的依赖交给编排器，由 Runsite 补齐同一任务的 SSH 连接。成功后恢复原 Installer 预检，预检通过后继续作业流程。`deferred_device_check=true` 须绑定现有容量守卫或站点允许的[单节点 Slurm Overlay 启动守卫](overlay/environment.md)。

Slurm 预检返回 `deferred_lib_checks=true` 时，按 `deferred_imports` 复验受影响的导入。若排入业务作业验证，先用与业务入口相同的 module、Conda 激活命令和 Python 运行导入检查，再启动业务代码。导入失败时退出并记录模块和错误。脚本尚未具备该检查且计算节点尚未复验时，按预检缺项续接。

首次解析队列后，用 `--resolution` 和 `--preflight-receipt` 从同一份资源解析和预检回执渲染脚本。每次渲染或提交分别核对 Runsite、Installer 绑定与适用预检，并在该次调用内复用已核验的数据。更新环境或预检后，使用对应回执重新渲染。

| status | 含义 | runtime 处理 |
|--------|------|-------------|
| `passed` | 环境就绪 | 设置 `preflight_passed=true`、`execution_readiness=ready`，进入 execute |
| `partial` | 必检项仍未确认 | 记录缺口和告警，完成预检后再提交 |
| `failed` | 环境有问题，installer 已进入修复流程 | 等待 installer 修复；修复成功后重新读取 `onescience.json`，从 preflight 重新开始 |
| `blocked` | 环境有不可修复的阻断 | 记录阻断原因，停止并向 orchestrator 报告 |

### 本地推理资源不足时重新选站

本地直跑的推理在提交前收到 Installer 容量失败回执时，优先处理本分支。适用原因是 `gpu_oom_all_gpus_insufficient`、`local_accelerator_unavailable` 或 `insufficient_local_resources`，且用户的通道约束允许 Slurm。Runtime 返回 `partial`，标明 `submission_state=not_submitted`、原容量证据和 Runsite 依赖，建议从 `discover` 恢复。依赖携带原请求并将 `execution_mode` 设为 `slurm`，保留用户的站点限制、资源需求、推理入口和尝试身份。缺包、入口错误和后端 ABI 问题沿对应的环境或代码流程处理。

编排器重选站点并绑定环境。Runtime 在 `discover` 重新读取配置，为新目标取得独立的 Installer 预检回执，然后按原尝试提交。已有作业记录时沿原记录观察或恢复。 [执行站点与环境交接](../../onescience-orchestrator/references/execution_handoff_contract.md#执行站点与环境交接)

## 4. SCnet 提交配置检查

当 `execution_channel=scnet_mcp` 且用户意图包含提交新任务时，先区分接入：`access_mode=mcp` 使用 Runsite 已绑定的平台目标及当前工具参数，不要求 `runtime.scnet` 密钥；按 [SCNet 执行](execute-scnet-skill.md) 校验所需提交能力。以下仅适用于 `access_mode=scnet`：

- 读取 `onescience.json.runtime.scnet`
- 必填字段：`region`、`partition`（提交给 scnet-chat 时映射为 `queue`）、`remote_work_dir`/`work_dir`
- 若缺失必填字段，设置 `next_action=onescience-runsite` 和 `blocking_reason=missing_scnet_submit_config`，由 runsite 补齐后回到 discover
- 用户自然语言中的 region/partition 只作为缺失字段线索，未写入 `onescience.json.runtime.scnet` 前不得据此提交任务

## 5. Output

preflight 至少产出：

- `execution_channel`
- `submission_target`
- `preflight_passed`
- `execution_readiness`
- `blocking_reason`
- `evidence.preflight`（来自 installer 的 preflight_result）
- `preflight_result`（installer 的完整返回）

一句话原则：

Preflight 只负责组装依赖输入、消费编排器返回的 `preflight_result` 并检查提交门禁。环境检测由 Installer 的 `preflight-validation.md` 负责；回执不适用或缺失时返回缺口，不绕过门禁。

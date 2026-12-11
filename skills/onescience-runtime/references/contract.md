# Contract

本文件说明 Runtime 的输入输出、通道归一及 Runsite / Installer 等依赖结构。依赖请求交回编排器正式派发，返回后续接 Runtime；本文件的技能交接不表示 Runtime 可自行调用其他专家或执行技能。内部工具/脚本与资源召回沿原协议。

## 固定阶段

有持久化记录的观察与取消走 [作业生命周期](job-lifecycle.md) 的重附着入口。四阶段和预检门禁适用于新提交。installer 的 `partial` 不放行新提交，纯告警且必检项通过由 installer 返回 `passed` 加告警。

`onescience-runtime` 对内固定拆成 4 个阶段：

1. `discover`
2. `preflight`
3. `execute`
4. `diagnose`

阶段顺序固定，不建议跳过前置阶段直接执行。

`execute` 阶段有硬门禁：只有当前轮次 `preflight` 明确产出 `preflight_passed=true`、`execution_readiness=ready`、`blocking_reason` 为空或 `none`，且 `evidence.preflight.status=passed`（来自 installer 的 `preflight_result`）后，才能读取或执行 execute 分支。缺少任一证据时，必须回到 `preflight` 重新委托 `onescience-installer` 执行环境就绪预检；不得因为已有 `execution_channel`、脚本路径、历史日志或用户要求"跑一下"而直接提交任务。

## 委托恢复不变量

`onescience-runsite` 与 `onescience-installer` 只负责解除 runtime 当前遇到的配置或环境阻断；它们成功后把控制权交回 `onescience-runtime`，由 runtime 继续原测试任务。

- Runsite、Installer 和 scnet-chat 是可建议的依赖承接者，不是 Runtime 可以自主调用的技能。
- 编排器核对授权、能力和依赖后正式派发，依赖产物返回编排器再续接 Runtime，不改变运行事实的 owner。
- 配置修复成功：重新读取Runsite 回执 `config_path` 绑定的任务配置，从 `discover` 重新开始，并继续走 `preflight -> execute -> diagnose`。
- 环境修复且 installer verify 成功：重新读取Runsite 回执 `config_path` 绑定的任务配置 与 `runtime.conda`，从 `preflight` 重新开始。preflight 将重新委托 installer 以 `installer_reason=preflight_validation` 执行环境就绪预检，验证通过后继续走 `execute -> diagnose`。
- 自动委托的 `next_action` 是内部交接标记，不是最终答复；不要在 runsite/installer 成功后停止在“已修复配置/环境”。
- 只有委托方被阻断、需要用户补充信息、installer verify 失败，或恢复后出现新的配置/环境/业务阻断时，才停止并报告当前阻断。
- 若恢复后发现问题已超出 runtime 的运行治理边界，例如需要新的代码实现、训练/推理策略调整、后续评估阶段路由或其他业务 executor 决策，runtime 返回 observation 与 recommendation 给 `onescience-orchestrator`，不自行切换到 `onescience-coder`、`onescience-trainer`、`onescience-infer` 等业务技能。
- 恢复后必须沿用原始测试意图、入口脚本、远程/本地边界和提交目标候选，不要把远程测试任务降级成本地 smoke test。

## 共享 phase context

建议在四阶段之间稳定传递以下字段：

- `run_site`
- `execution_mode`
- `access_mode`
- `execution_channel`
- `preflight_passed`
- `submission_target`
- `execution_readiness`
- `blocking_reason`
- `submission_state`
- `execution_state`
- `log_state`
- `evidence`

其中：

- `run_site/execution_mode/access_mode/execution_channel` 解决“走哪条链路”
- `submission_target` 解决“往哪里执行”
- `execution_readiness/blocking_reason` 解决“当前能不能继续”
- `submission_state/execution_state/log_state` 解决“现在跑到哪一步”

## 执行三元组与通道归一

进入 discover 时核对当前 `onescience.json` 与编排器已绑定的正式站点校验回执。已有适用证据时复用。缺校验、远程连接证据或必要配置时，向编排器回传站点依赖，收到正式回执后重新读取配置，再归一三元组并派生 `execution_channel`。

规范字段：

- `run_site`: `local | remote`
- `execution_mode`: `slurm | empty_or_none`
- `access_mode`: `ssh | scnet | mcp | empty_for_local`

标准映射：

- `(local, none, empty)` -> `local_direct`
- `(local, slurm, empty)` -> `local_slurm`
- `(remote, none, ssh)` -> `ssh_direct`
- `(remote, slurm, ssh)` -> `ssh_slurm`
- `(remote, none, scnet)` -> `scnet_mcp`
- `(remote, slurm, scnet)` -> `scnet_mcp`，表示通过 SCnet 平台提交带队列/资源参数的任务，不在 runtime 中直接执行 `sbatch`

- `(remote, none|slurm, mcp)` -> `scnet_mcp`，使用平台托管凭据及真实 MCP 能力，按 [SCNet 执行](execute-scnet-skill.md) 处理提交与受控回退

兼容归一仅在 discover 使用：

- `execution_mode=slurm` 表示调度执行
- `execution_mode` 为空、`none`、`None` 或 `null` 时，视为非调度直接执行
- `access_mode=scnet` 表示 SCnet 平台接入
- `access_mode=ssh` 表示 SSH 接入
- `run_site=local` 且 `access_mode` 为空、缺失、`none`、`None` 或 `null` 时，视为本地访问路径
- `enabled=false` 时，脚本不应激活 conda；`enabled=true` 时才允许使用 `activate_script`
- 若读到旧写法，只归一到上述三元组语义，不让旧字段反向驱动 routing

若归一后仍无法映射到上述 5 条通道，则：

- `next_action=onescience-runsite`
- `blocking_reason=unsupported_execution_tuple` 或 `config_tuple_conflict`
- 将站点依赖交回编排器，由其正式派发 Runsite 补齐配置；无需向用户二次确认。
- runsite 成功补齐或确认配置后重新读取Runsite 回执 `config_path` 绑定的任务配置，从 `discover` 恢复，并继续原测试任务。

## 共享输入分层

### 1. 项目配置

从 Runsite 回执及其 `config_path` 绑定的任务配置取得下列字段。旧任务缺少站点回执时可读取旧配置中的模块和环境变量。

- `runtime.execution_profile.*`
- `runtime.conda.*`
- `runtime.scnet.*`（SCnet 提交任务的 region、partition/queue、work_dir 与资源参数主来源）
- `execution_target.modules`
- `runtime.script.work_dir`
- `runtime.script.*`
- `runtime.cluster.*`
- `runtime.target.*`
- `execution_target.env_vars`
- `runtime.ssh.work_dir`
- `runtime.ssh.*`
- `runtime.scnet.work_dir`

`runtime.conda` 只有两种有效形态：

- `{"runtime": {"conda": {"enabled": false}}}`
- `{"runtime": {"conda": {"enabled": true, "env_name": "...", "activate_script": "..."}}}`

只有 `enabled=true` 时，执行模板才会渲染 conda 激活步骤；`enabled=false` 时必须跳过激活步骤，直接以当前目标环境做 readiness 检查。

启用 Conda 时，配置可包含用于绝对路径激活的 `env_prefix`。当前环境绑定包含 `python_executable` 时，预检和业务启动均使用该解释器绝对路径。

`runtime.conda` 缺失、`enabled` 缺失或结构不属于上述两种形态时，不能默认解释为 `enabled=false`。runtime 在 preflight 阶段已通过编排器派发 Installer（`installer_reason=preflight_validation`）执行环境就绪预检，installer 的 `preflight-validation.md` 将处理 conda 配置校验并在需要时进入发现/修复流程。

`execution_target.modules` 的值按顺序逐个执行 `module load <module>`。

### SCnet 提交配置

凡是通过 `scnet-chat` 提交任务的工作流，runtime2 必须先读取 `onescience.json.runtime.scnet`，并把下列字段归一后交给 `scnet-chat`：

- `region`：SCnet 区域；必须显式传入或先切换到该区域，不依赖缓存默认区域。
- `partition`：OneScience 规范字段；提交给 scnet-chat 时映射为 `queue` / `--queue`。`queue` 只作为兼容别名。
- `remote_work_dir` 或 `work_dir`：映射为 `--work-dir`。
- `nodes`/`nnode`、`ppn` 与 `cpus_per_task`（不视为等价别名）、`gpus_per_node`、`dcus_per_node`、`memory`/`job_mem`、`time_limit`/`wall_time`、`job_name`：按 scnet-chat 的显式参数透传。

禁止把 `runtime.cluster.partition` 当成 SCnet `partition` 的默认值；SSH/SLURM 集群配置和 SCnet 平台提交配置必须分开。若 `runtime.scnet` 中缺少提交必需字段，应自动委托 `onescience-runsite` 补齐，而不是让 `scnet-chat` 自行选择默认队列。

### Slurm 作业资源

适用于 `local_slurm`、`ssh_slurm` 及 SCNet Slurm 训练。消费 `inputs.resource_requirements`，不重新召回算力专家。按 [作业资源解析](job-resource-resolution.md) 调用确定性合并工具；SCNet 先按实际 provider 归一，不混用配置命名空间。

| 字段 | 含义及模板映射 |
|---|---|
| `slurm.nodes`、`slurm.gpus_per_node` | 节点数、每节点卡数 → `cluster.nodes`、`cluster.gpus_per_node` |
| `slurm.ntasks_per_node`、`slurm.cpus_per_task` | 每节点 Slurm task 数、每 task CPU 数 → 同名 `cluster` 字段；按启动器区分 task 与训练 rank |
| `slurm.memory` | 每节点主机内存，含余量，归一为 Slurm 单位（如 `64G`）→ `cluster.memory` / `--mem` |
| `slurm.time_limit` | 单作业 walltime（如 `02:00:00`），不含排队 → `cluster.time_limit` |
| `device_memory_gib` | 每卡所需显存（GiB，含峰值及余量），仅用于匹配目标卡型，不映射到 `--mem` |
| `evidence` | 入口、输入规模、精度、并行策略、估算假设和来源 |

缺少依据的字段留空，估算不代表已分配资源。作业参数按以下规则处理：

1. 按字段合并为本次 `job_cluster`：`inputs.job_resources`（用户明确参数、固定并行规模）> `resource_requirements.slurm` > `runtime.cluster` 站点默认值。用户明确指定的已有配置值同样受保护；来源不明的配置值不擅自视为默认值覆盖。仅补缺省参数，最终值及来源记入 `evidence.execute.job_resources`，不写回 `onescience.json`。
2. 核对用户预算、训练并行规模和目标分区的节点、GRES、CPU、主机内存及 walltime 限制。估算超过用户限制，或节点/卡数与固定并行规模冲突时，交回 orchestrator；不静默截小申请或修改训练策略。
3. 每卡显存只与目标分区卡型或计算节点证据比较，不能用提交机/登录节点显存判断。容量未知则标待核验，交 installer 在目标侧补证；配置声明不作为实际容量证据。
4. preflight 使用同一份 `job_cluster` 和资源需求；通过后将 `job_cluster` 映射到现有模板的 `cluster.*`，其余站点、环境和入口字段沿原流程渲染。冲突未解除不得提交；重试也保留需求和用户限制。

### 2. 语义环境线索

用户自然语言中的 Host、队列、区域、设备类型、module、conda 或远端路径只表示候选事实。未经过当前通道确认前，不要把这些线索直接升级为最终提交目标或环境已 ready 结论。

### 3. 执行证据

建议对内按阶段保留：

- `evidence.discovery`
- `evidence.preflight`
- `evidence.execute`
- `evidence.diagnose`

当 `execution_mode=slurm` 进入资源调整流程时，`evidence.execute` 还应保留：

- `slurm_adjustments.original_cluster`
- `slurm_adjustments.adjusted_cluster`
- `slurm_adjustments.feedback_signal`
- `slurm_adjustments.probe_commands`
- `slurm_adjustments.candidate_partitions`
- `slurm_adjustments.retry_count`

## 统一日志目录

runtime 的执行证据必须绑定到当前测试目录，而不是项目根目录的隐藏日志目录。

- `work_dir` 优先取 `runtime.script.work_dir`；缺失时回退到 `runtime.script.code_path` 所在目录。
- 从任务布局取得本地日志目录，缺省使用任务根的 `logs/` 并按作业尝试定位。
- 远程 SSH/SCnet 执行时，远端日志先落在远端测试目录的 `logs/`，按本次作业的日志来源同步到本地绑定路径，回执用 `local_log_dir` 返回实际路径。
- 禁止把远程任务日志下载到 `.onescience/logs/<job_name>/` 作为最终落盘位置。
- `job_name` 只作为作业名、日志文件名前缀或任务识别字段，不再派生本地日志子目录。

## Runsite handoff contract

当 discover、preflight、execute 或 diagnose 发现配置问题时，统一自动交给 `onescience-runsite`，交接结构至少包含：

- `next_action=onescience-runsite`
- `config_reason`
  - `validate_runtime_config`
  - `missing_runtime_config`
  - `unsupported_execution_tuple`
  - `config_tuple_conflict`
  - `missing_work_dir`
  - `wrong_script_path`
  - `wrong_module_name`
  - `wrong_cluster_config`
  - `missing_scnet_submit_config`
  - `slurm_resource_retry_exhausted`
  - `slurm_resource_adjustment_requires_confirmation`
- `resume_target=onescience-runtime`
- `resume_phase=discover`
- `execution_context`
- `evidence`

调用规则：

1. 将站点依赖交回编排器，由其正式派发 Runsite；不要向用户二次确认是否委托。
2. runtime 自身不直接改写 `onescience.json`；由 runsite 按其规则创建、补齐、复用或补问。
3. runsite 成功补齐或确认配置后，runtime 必须重新读取Runsite 回执 `config_path` 绑定的任务配置，从 `discover` 重新开始，并继续原测试任务；不得把 runsite 的成功交接作为最终输出。
4. runsite 若需要用户补充字段、远程连接验证失败或无法写回配置，runtime 才停止并报告阻断。

## Installer handoff contract

runtime 在 preflight 阶段通过编排器派发 Installer 执行环境就绪预检，交接结构至少包含：

- `next_action=onescience-installer`
- `installer_reason`
  - `preflight_validation`（preflight 阶段完整环境就绪预检，runtime 不再自行做环境探测）
  - `missing_conda_config`
  - `conda_unusable`
  - `python_not_ready`
  - `onescience_not_ready`
  - `missing_packages`
  - `distributed_runtime_not_ready`
- `config_problem`
  - `missing_work_dir`
  - `wrong_script_path`
  - `wrong_module_name`
  - `wrong_cluster_config`
- `resume_target=onescience-runtime`
- `resume_phase=preflight`
- `execution_context`
  - `run_site`
  - `execution_mode`
  - `access_mode`
  - `execution_channel`
- `transport_context`
  - `runtime.ssh.work_dir` / `runtime.scnet.work_dir` 或等价字段
- `evidence`（若为环境修复后恢复，传入之前收集的 evidence）

恢复规则：

1. 向编排器返回所需环境动作与输入，由其正式派发 Installer；已有授权不因交接要求用户再次确认。
2. 若 `installer_reason=preflight_validation`，installer 完成检查后返回 `preflight_result`。`passed` 进入 execute，`partial` 保留在预检，`failed` 进入修复，`blocked` 报告阻断。
3. 若 `installer_reason` 为环境修复：installer 完成环境修复并 verify 成功后，runtime 重新读取 `onescience.json.runtime.conda`，从 `preflight` 重新开始（将重新以 `preflight_validation` 委托 installer 做预检）。
4. runtime 不负责写回安装成功状态，只消费修复后最新的 `onescience.json`。
5. installer 若 verify 失败、安装被阻断或需要用户授权/补充信息，runtime 才停止并报告阻断。

## 稳定输出

已有作业返回真实运行 ID 或进程身份、终态和退出信息、状态来源、日志位置、已回收文件清单与同步状态。未回收或未核实的证据保留状态。同一文件是否满足模型语义由 trainer、infer 或评测 owner 判定。

runtime 对外至少稳定输出：

- `execution_channel`
- `execution_mode`
- `access_mode`
- `submission_state`
- `execution_state`
- `log_state`
- `blocking_reason`
- `next_action`

若进入执行与诊断链，建议同时输出：

- `submission_target`
- `job_id` 或 `task_id`
- `local_log_dir`
- `synced_logs`
- `sync_status`
- `status_source`
- `log_readiness`
- `slurm_resource_adjusted`
- `adjusted_cluster_overrides`
- `retry_count`

一句话原则：

`onescience-runtime` 负责"发现执行链路、做执行调度、回收日志并给出基础诊断"。配置补齐自动交给 `onescience-runsite`，环境就绪检测与修复通过编排器派发 Installer。runtime 不自行做环境探测。

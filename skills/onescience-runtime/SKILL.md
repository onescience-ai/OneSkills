---
name: onescience-runtime
description: OneScience 统一运行与基础诊断技能。按 discover、preflight、execute、diagnose 执行获准任务，依据运行站点和实际能力管理本地、SSH、SLURM、SCNet 通道，保存作业与日志证据。站点、环境和平台技能依赖交编排器派发并续接；不自行调度其他专家或执行技能。
type: executor
capabilities:
  owns:
    - 明确要求的训练监控预检与事件验证
    - 已有训练监控数据查看与采集诊断
    - 运行通道判定
    - preflight预检
    - 任务提交
    - 作业资源合并与 Slurm 参数校验
    - 持久化作业观察、取消、重附着和产物回收
    - 日志回收
    - 执行诊断
    - SLURM/SSH/SCnet运行治理
    - 科研试验预算原子预留、去重、结算与续研快照
  not_owns:
    - 代码生成
    - 环境安装
    - 训练策略
    - 推理逻辑
    - 专家及执行技能的正式调度
    - 优化目标、科学追投和预算分配策略决定
  inputs:
    - runnable_entry
    - config
    - execution_target
    - resource_requirements
    - job_resources
    - training_contract
    - site_policy
    - target_identity
    - site_facts
    - user_limits
    - remote_input_manifest
    - onescience.json
    - job_control 或已有作业记录引用
    - ledger_action 与 candidate_or_selector
  outputs:
    - run_evidence
    - failure_classification
    - logs
    - 在途作业引用和持久化运行证据
    - campaign_admission 与 experiment_ledger_snapshot
  downstream:
    - onescience-installer
    - onescience-runsite
    - scnet-chat
  prereq:
    - 运行模式需要可运行入口及适用站点证据，账本模式需要批准协议和项目 Task State
  intent_aspects:
    - runtime_verification
    - job_submission
    - job_lifecycle
    - execution_diagnosis
  operation_types:
    - run
    - diagnose
    - inspect
    - reserve_experiment_trial
    - settle_experiment_trial
    - snapshot_experiment_ledger
    - open_experiment_round
    - record_evidence_access
  artifact_types:
    - log
    - report
    - experiment_admission
    - experiment_ledger_snapshot
  domains:
    - general
  trigger_keywords:
    - 运行
    - 提交作业
    - 查看日志
    - 恢复作业
    - 取消作业
    - 诊断
    - SLURM
    - SCnet
    - 跑起来
    - 查看训练曲线
    - 训练监控没有数据
    - 验证训练监控
---

## 输入获取方式

本技能支持两种输入方式：

1. **上下文 handoff**（默认）：从调用方传入的 `step_handoff` 获取任务信息。
2. **文件 handoff**（autonomous_mode）：读取调用方绑定的本次交接文件，完成后原子写回对应回执。

已有任务沿已绑定的交接路径恢复。未指定文件交接时使用上下文 handoff。

文件交接格式参见 `skills/onescience-orchestrator/references/file_handoff_contract.md`。

# OneScience Runtime

## 调度边界

编排器派发的业务执行统一进入 Runtime，覆盖数据处理、数据集构建、训练、推理、评估等本地和远端入口。接收已准备的入口、参数、任务输入、预期产物及站点和环境回执，按当前通道执行并返回运行证据。领域技能接收运行证据并验收业务结果。 [业务入口执行交接](../onescience-orchestrator/references/execution_handoff_contract.md#业务入口执行交接)

Runtime 决定当前运行职责内的命令、通道操作和基础诊断；需要 Runsite、Installer、scnet-chat 或其他技能时，在正式结果返回缺项、所需输入输出、建议承接者与恢复位置，由编排器派发。正文和 references 的技能“交接/委托”均指这一依赖流，不授权 Runtime 自行调用 expert / executor。资源召回和 Runtime 自有工具/脚本执行沿原协议。

已有合格站点、预检或平台回执时核对后复用；未取得时通常以 `partial` 请求补依赖，真实授权/能力缺失按契约阻断。恢复保持原入口、试验身份、预算和作业引用，不把一次依赖交接变为重复提交或新试验。

## 明确要求的训练监控验证、查看与诊断

用户请求或 handoff 明确要求训练监控时，先读取 `references/training_monitoring.md`，通过 resource 获取公共接口与验收知识；沿用当前运行治理和 installer 预检，不修改训练代码。普通训练不主动新增监控。仅查看或只读诊断既有数据时只执行获准的只读分支，不因下文默认运行流程启动训练、汇总、安装或改写配置；数据、作业、代码接入和展示状态分别报告。

## 任务路径与连接

本地、SSH、Slurm 和 SCNet 使用各自原生通道。按交接的 `task_dir` 读取站点配置和环境回执，按 `output_root` 和 `task_id` 定位任务状态和作业记录。工作目录与业务产物目录分别绑定。上传、提交、查询和回收复用该任务的连接和凭证引用。历史作业沿用已记录的目录、连接和作业身份。[任务路径](../onescience-orchestrator/references/task_state_contract.md#状态结构)

## 执行流程

先按当前动作分流：`inputs.ledger_action=reserve|settle|snapshot|open_round|record_access` 读取[预算账本](references/experiment-ledger.md)，只执行 Runtime 内部记账动作，不进入 discover/preflight、不启动训练或提交作业。其它运行、观察和监控动作继续下文。账本不再作为独立技能派发。

有业务步骤身份的新作业按 [作业生命周期](references/job-lifecycle.md) 使用持久化工具。`submit_and_wait` 为默认动作，同步等待跨观察窗口保持同一尝试。`observe`、`cancel` 使用已有工作区、步骤和运行记录，进入原通道观察分支，无需重新安装或预检。

新作业按 `discover -> preflight -> execute -> diagnose` 处理。提交时传任务内已绑定的 `preflight_receipt`，Runtime 从回执校验就绪与站点环境。缺少证据时回到 `preflight`。已绑定作业的等待、查询、取消和回收沿原运行记录执行。

新业务执行按任务配置绑定的 `runtime.environment.mode` 读取[直接安装环境启动](references/direct/environment.md)或[个人 Overlay 启动](references/overlay/environment.md)。旧运行记录缺少模式时沿用其直接安装绑定。新执行使用 Runsite 回执中的选择。

训练和 Slurm 作业先读 [作业资源解析](references/job-resource-resolution.md)。本地或 SSH Slurm 的新提交按该流程运行 `prepare_slurm_job.py`，读取任务配置并选择当前队列。缺少站点配置或环境绑定时按结果交编排器补齐。保存解析回执，以同一 `job_cluster` 完成预检、渲染和提交。

训练输入准备使用已选站点。在本端通过 Runsite 的 `auto --verify` 核验配置和回执，再将该回执与 `resource_retrieval_request` 的内层对象交给目标通道执行 `python3 scripts/prepare_training_resources.py --runsite <站点回执JSON> --input <资源需求JSON>`。Runtime 使用站点回执中的目标任务运行目录。Resource Fetch 复用已绑定的共享根。把 `artifact_layout` 随资源请求传给 Runtime，缺项由 Resource Fetch 按任务内数据、权重及模型代码角色发布。远端准备同时提供该脚本与 resource-fetch 的三个脚本。工具安装布局不同时用 `--fetch-script` 指向目标机的资源入口。准备结果为 `success` 后，把 `remote_input_manifest` 合并到训练输入清单，提交前核验计算节点可读。平台只支持作业执行时，在同一站点派发独立准备作业，取得成功回执后再提交训练。 [训练任务资源准备](../onescience-resource-fetch/references/provision_contract.md#训练任务资源准备)

### 1. discover

按 Runsite 回执中的 `config_path` 读取 `<任务目录>/.onescience/onescience.json`。缺少适用回执时向编排器请求 Runsite，并保存 discover 恢复点。取得新回执后重读配置，再消费：

- `runtime.execution_profile.run_site`
- `runtime.execution_profile.execution_mode`
- `runtime.execution_profile.access_mode`

`execution_channel` 由配置三元组派生。`local / null / ""` 走 `local_direct`，`local / slurm / ""` 走 `local_slurm`。远端 `mcp` 或 `scnet` 走 `scnet_mcp`，由 `access_mode` 区分平台接入方式。远端 SSH 配置派生 SSH 通道。需要换站或换通道时，携带当前尝试证据交编排器续接 Runsite。

需要进入 discover 细节时，读取：

- `./references/discover.md`

### 2. preflight

Slurm 作业先按 [作业资源契约](references/contract.md#slurm-作业资源) 合并本次申请参数，再交给 installer 预检；估算只补未指定参数，不改站点配置。

discover 得到通道后不自行执行环境检测。preflight 的环境预检由编排器派发 Installer；已有同一入口、环境与资源条件下的适用回执可核对后复用：

1. 按 [预检交接](references/preflight.md)传入运行通道、当前环境绑定、入口脚本路径和业务依赖。
2. 以 `installer_reason=preflight_validation` 准备依赖请求，返回编排器正式派发，不直接调用技能
3. 编排器以正式 `preflight_result` 续接 Runtime：
   - `status=passed`：设置 `preflight_passed=true`、`execution_readiness=ready`，进入 execute
   - `status=partial`：记录未完成的预检项和建议，保留在预检阶段。纯告警且必检项通过时由 installer 返回 `passed` 加告警。
   - `status=failed`：installer 已进入修复流程；修复成功后重新读取 `onescience.json`，从 preflight 重新开始
   - `status=blocked`：本地推理容量失败时按预检回退处理。其余阻断向编排器报告具体原因。 [预检回退](references/preflight.md#本地推理资源不足时重新选站)

环境就绪检查按当前模式由 Installer 执行。Runtime 使用 Installer 返回的预检状态和证据。

### 3. execute

预检通过后，按 `execution_channel` 读取适用通道，按绑定模式初始化环境。`direct` 从 `runtime.conda` 判断是否激活 Conda。`overlay` 使用[已核验的 Overlay 初始化](references/overlay/environment.md)。

进入 execute 前必须重新核对（证据来自 installer 的 `preflight_result`）：

- `preflight_passed=true`（installer 返回 `status=passed`）
- `execution_readiness=ready`
- `blocking_reason` 为空或 `none`
- `evidence.preflight.status=passed`（来自 installer 的 preflight_result.status）

任一缺失或为 false 时，禁止读取 execute 分支，回到 preflight 向编排器报告缺失或失效的预检依赖。环境修复由编排器派发；收到正式修复/预检回执后重新读取配置并恢复，不重复发起已在途的修复。

各执行通道共用[确认数据首次访问检查](references/job-lifecycle.md#确认数据首次访问)。仅在当前动作将首次读取科研闭环中绑定的确认数据时触发，核对后再启动、提交或恢复可能发生读取的命令。

execute 分支映射：

- `local_direct` -> `./references/execute-local-direct.md`
- `local_slurm` -> `./references/execute-local-slurm.md`
- `ssh_direct` -> `./references/execute-ssh-direct.md`
- `ssh_slurm` -> `./references/execute-ssh-slurm.md`
- `scnet_mcp` -> `./references/execute-scnet-skill.md`（`access_mode=mcp` 走 MCP，`access_mode=scnet` 走 `scnet-chat`）

### 按需工具执行

仅当当前动作明确要求局部激活分析，且已有冻结层和配对输入时，按资源协议取得 `local-activation-patch` 的白名单资产并经适用运行通道执行。回传局部受控响应的证据，交专业规划判断其含义。

### 进度监控与超时策略

对于预估执行时间 > 10 分钟的任务，应采用分段式执行策略，避免单次长超时后进度完全丢失：

1. **分段超时**：将单次长超时（如 3600000ms）拆分为多段较短的超时（如每段 600000ms），每段结束后检查中间产物：
   - 检查日志文件是否有新的输出行（对比行数变化）
   - 检查预期输出目录是否出现新的中间文件
   - 若连续 2 段无任何进度变化，判定为卡死，触发 diagnose

2. **中间产物检查点**：
   - 批量任务应在每个批次完成后写入中间状态文件（如 `checkpoint_batch_<N>.json`），记录已完成的数据项索引
   - 超时恢复时，通过中间状态文件判断已完成进度，仅处理剩余任务，避免全部重来
   - 参考案例：大批量序列推理被超时中断，若有进度文件则可在超时后从断点续跑

3. **并行化证据**
   - 可并行批处理从 Runsite 和 Installer 回执读取可用设备数，按已验证资源给出分片建议。
   - 建议格式：`本任务涉及 {N} 个独立数据项，当前可用 {G} 个 GPU，建议拆分为 {S} 个分片并行执行`

### 日志落盘策略

进入 execute 阶段后，从交接取得任务根、执行工作目录和日志绑定。适用默认布局时，本地日志在任务根的 `logs/` 下按任务、步骤、尝试和适用轮次保存。结果的 `local_log_dir` 返回实际路径，已有作业沿原记录恢复。

- `local_direct` / `local_slurm`：在测试目录内创建 `logs/`，stdout/stderr、`*.out`、`*.err` 均写入或复制到该目录。
- `ssh_direct` / `ssh_slurm` 使用 Runsite 绑定的最终远端任务目录，远端日志写入该目录的 `logs/`。任务结束后用 `rsync/scp` 同步到已绑定的本地日志目录。
- `scnet_mcp`：交接给平台执行方时显式传入本次绑定的本地日志目录。
- `job_name` 只用于作业名、日志文件名前缀或远端任务识别；不再作为本地日志目录的额外子目录。

> 已绑定日志目录下的日志与 runtime 声明的输出文件，只有在 preflight 通过并进入真实 `execute` 阶段后，才可作为权威训练 / 推理 / 评测运行证据。runtime 不得为了满足 expected outputs 而创建占位或合成的 `trainer.log`、`train.log`、`metrics.json`、`predictions.json`、`targets.json` 等证据文件；若在 `execute` 前被阻断，应输出结构化状态、阻断原因和缺失产物信息，而不是补造运行结果。

若 `execution_mode=slurm` 且 `sbatch`、`squeue`、`sacct` 或作业日志反馈 partition / GRES / GPU 数 / memory / CPU / node 资源不可用，继续读取：

- `./references/slurm-resource-retry.md`

渲染脚本模板时只使用最小模板资产，并按执行通道与目标硬件做确定映射：

以下路径的 `<mode>` 取已绑定的 `direct` 或 `overlay`。使用 `prepare_slurm_job.py` 渲染脚本及同名 `.launch.json`。

- `local_direct` -> `./assets/templates/<mode>/local_direct.sh`
- `ssh_direct` -> `./assets/templates/<mode>/local_direct.sh`
- `local_slurm` 且目标硬件为 CPU -> `./assets/templates/<mode>/slurm_cpu.sh`
- `ssh_slurm` 且目标硬件为 CPU -> `./assets/templates/<mode>/slurm_cpu.sh`
- `local_slurm` 且目标硬件为 DCU -> `./assets/templates/<mode>/slurm_dcu.sh`
- `ssh_slurm` 且目标硬件为 DCU -> `./assets/templates/<mode>/slurm_dcu.sh`
- `local_slurm` 且目标硬件为 GPU -> `./assets/templates/<mode>/slurm_gpu.sh`
- `ssh_slurm` 且目标硬件为 GPU -> `./assets/templates/<mode>/slurm_gpu.sh`
- 仅当预检已确认多机多卡 torchrun 入口与所需字段齐备时，SLURM 分支才允许改用 `./assets/templates/<mode>/slurm_gpu_multinode_torchrun.sh`

需要查阅 DCU Slurm 的提交参考时，按任务绑定的 `runtime.environment.mode` 选择文件。

- `direct` 使用 `./assets/direct.slurm`。
- `overlay` 使用 `./assets/overlay.slurm`。`overlay.setup` 根据 [固定 Base 激活脚本](references/overlay/environment.md) 渲染激活命令。加载个人 Overlay 时使用 `source ... --overlay "$overlay_name"`，名称取自已验证的 `runtime.overlay.overlay_name`：OneScience 固定为 `<账号名>-onescience`，FlagOS-OneScience 固定为 `<账号名>-flagos-onescience`。仅加载 Base 时使用 `source ... --`。

### 4. diagnose

执行结束后，基于状态、日志与错误证据进入基础诊断。

需要进入诊断细节时，读取：

- `./references/diagnose.md`

不要把所有执行分支一次性读入上下文；只继续当前命中的通道文件。

## Resume Invariant

`onescience-runsite` 和 `onescience-installer` 是 runtime 的中途修复步骤，不是最终任务终点。

- Runsite、Installer 和 scnet-chat 是可建议的依赖承接者，实际派发归编排器；Runtime 不以 `downstream` 自行调用。
- 编排器补齐站点回执后重新读取 `onescience.json`，从 discover 恢复；环境修复且 verify 成功后读取配置与 conda，从 preflight 恢复原任务。
- `next_action` 中的旧技能名称只解释为建议，不是已 dispatch 的凭据。返回正式结果与恢复条件后由编排继续；已有授权不因交接重新确认。
- 恢复时沿用原始用户意图、测试入口、运行通道候选和已确认的远程边界；不要因修复完成而替换成新的本地最小验证。
- 若 diagnose 或执行证据表明后续问题已超出 runtime 的运行治理边界（例如需要新的业务代码实现、训练/推理策略重定义、后续评估阶段选择等），runtime 只返回 `execution_result` 中的 observation / recommendation，由 `onescience-orchestrator` 决定下一技能；runtime 不自行切换到 `onescience-coder`、`onescience-trainer`、`onescience-infer` 等业务 executor。

## Hard Gates

- Runtime 不直接改写用户的 `onescience.json`；discover 核对正式站点回执，缺失或冲突时由编排派发 Runsite 检查、复用、验证或补齐，Runtime 不自行加载其正文执行。
- `onescience-runsite` 完成校验、确认可复用或补齐配置后，runtime 必须重新读取 `onescience.json` 并从 `discover` 继续；不要直接使用 runsite 调用前缓存的三元组或历史 `execution_channel`。
- 配置缺失、三元组无法归一或关键字段冲突时，记录站点依赖并可建议 Runsite，交回编排器；不自行猜测或调用。依赖完成后重新读取配置，从 discover 续接原任务，不仅因技能交接向用户二次确认。
- 远程执行意图优先于任何本地最小验证建议。只要用户明确要求远程执行、提交到 SLURM 或提交到 SCnet，就不要在本地执行业务脚本替代远程验证。
- 未完成 preflight 或 preflight 未通过时，禁止进入 execute。不得因为已有 `execution_channel`、已有脚本路径、用户说"跑一下"或存在历史 `onescience.json` 就跳过环境就绪检查。preflight 已由编排器派发 Installer 执行，runtime 只消费 installer 返回的 `preflight_result.status`。
- 若 installer 返回 `preflight_result.status=failed` 且 installer 已在修复流程中，等待 installer 修复完成后重新读取 `onescience.json` 并从 `preflight` 恢复；不自行判断环境是否可用。
- 命中需 scnet-chat 承接的平台动作时，向编排器返回具体动作、配置、原作业引用和所需回执；Runtime 消费正式结果做基础诊断与续接，不直接调用该技能。实际 MCP 工具操作仍按已选通道契约执行。
- 通过 `scnet-chat` 提交任务前，必须先读取 `onescience.json.runtime.scnet` 中的 `region`、`partition`/`queue`、`remote_work_dir`/`work_dir`、资源参数和作业名等信息；`partition` 归一为 scnet-chat 的 `--queue` 参数。不要依赖 scnet-chat 的缓存默认区域或默认队列，也不要用用户自然语言里的 region/partition 直接覆盖该配置。
- 不要在代码入口、探针脚本或远端提交目标缺失时继续提交空作业。

### autonomous_mode 下的预检自动修复

当上游 `step_handoff.execution_flags.autonomous_mode` 为 `true` 时：

1. 若 preflight 返回 `preflight_passed=false`，将 Installer 修复建议及 `installer_reason=preflight_validation`、继承授权交回编排器派发。
2. 修复完成后重新读取 `onescience.json`，从 `preflight` 恢复。
3. 最多自动重试 2 次；2 次后仍失败则返回 `status: blocked` 并输出具体原因。
4. 若执行的业务代码运行失败（execute 阶段返回非零），自动进入 diagnose 流程获取诊断信息，并尝试基础修复；修复后自动重跑，最多 2 次重试。

## Output Contract

阶段汇报和最终输出至少包含：

- `execution_channel`
- `execution_mode`
- `access_mode`
- `preflight_passed`
- `submission_state`
- `execution_state`
- `log_state`
- `blocking_reason`
- `next_action`

若进入执行阶段，建议继续输出：

- `config_source`
- `region`
- `partition` 或 `queue`
- `submission_target`
- `job_id` 或 `task_id`
- `local_log_dir`
- `synced_logs`
- `sync_status`
- `status_source`
- `log_readiness`

若 `execution_mode=slurm` 且进入资源反馈调整流程，继续输出：

- `slurm_resource_adjusted`
- `adjusted_cluster_overrides`
- `retry_count`
- `retry_reason`
- `candidate_partitions`

## 持久化训练监控要求

本节仅适用于 OneCode 中用户明确要求监控，或已有训练任务配置要求监控的训练。普通代码生成、未要求监控的训练和其他宿主继续使用各自原有流程，无需为本节额外登记 OneCode 平台任务。

在上述场景中，通过原有提交工具为本次执行携带 onecode_execution={task_type:"training",monitoring:{enabled:true}}，不提前登记训练脚本。MCP 同时在 monitoring.work_dir 提供本次实际绝对工作目录，沿用真实提交连接和区域；SSH/本地复用实际执行连接及其允许目录。生成代码使用注入的 ONECODE_TENSORBOARD_DIR 写本次事件，平台直接绑定该目录，默认采集不要求生成或等待 runtime.json；仅自定义目录发现或 SCNet 实际子作业身份交接复用标准报告辅助，不自行拼装 JSON。不把项目默认目录当作采集授权范围。只生成代码时交付这些接入逻辑与说明，不登记运行、不提交作业。跨会话执行依据当前请求或明确继承的 handoff 判断监控需求，不扫描脚本或创建入口清单。

## 训练与监控就绪状态

训练预检保持业务必需依赖、模型、数据和设备门禁。监控后端按监控任务卡选择：OneScience 优先，组件不可用时使用原生 TensorBoard；两个后端都不可用才单列 unavailable/warnings。平台身份和采集连接单独诊断，不通过更换 writer 绕过。禁止安装时不自动补包，原生已有依赖仍可使用；监控失败不改变训练 readiness、退出码或触发重训。

## 训练监控知识

通过 resource 取得 pytorch-training-monitoring-integration、onescience-training-monitoring 和 native-tensorboard-monitoring 的真实正文；OneCode 另取 onecode-training-monitoring。任务卡统一维护正常流程和后端策略，各工具卡提供接口与示例。正常生成、提交和训练不额外执行 verify，也不要求召回监控验收契约；仅用户明确要求验证或诊断时读取 training-monitoring-verification。

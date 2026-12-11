# Execute SCnet Skill

有业务步骤身份时，先按[作业生命周期](job-lifecycle.md)预留尝试。持久化作业名、关联标记及真实回执。原尝试明确未提交时才可从 SCNet MCP 切换到 SCNet 技能或 SSH。

当 `execution_channel=scnet_mcp` 时读取本文件。该通道涵盖两种 `access_mode`：

- `access_mode=scnet`：走本文件下文的 `scnet-chat`（HTTP API，需用户提供 `runtime.scnet` 密钥）流程。
- `access_mode=mcp` 走当前会话的 SCNet MCP 工具。需要换通道时由编排器续接 Runsite。

## Inputs

- `execution_channel=scnet_mcp`
- `submission_target`
- `runtime.environment.mode`
- `runtime.conda`（`direct` 模式）或 `runtime.overlay`（`overlay` 模式）
- `onescience.json.runtime.scnet`（仅 `access_mode=scnet`）
- `execution_target.modules`
- `runtime.script.work_dir`
- `runtime.script.code_path`
- `runtime.script.job_name`
- `runtime.scnet.work_dir`
- `job_cluster`、`resource_requirements`、`remote_input_manifest`
- `runtime.target.*`
- `execution_target.env_vars`
- `evidence.preflight`
- 用户当前意图：提交新任务 / 观察已有任务 / 平台管理动作

## Entry Gate

进入本执行分支前必须已有当前轮次 preflight 证据（来自 installer 的 `preflight_result`）：`preflight_passed=true`、`execution_readiness=ready`、`evidence.preflight.status=passed`。任一缺失或失败时，不得通过 MCP 或 `scnet-chat` 提交新任务，必须回到 `preflight` 重新委托 `onescience-installer`（`installer_reason=preflight_validation`）执行环境就绪预检。

## Routing Boundary

`scnet_skill` 表示 `run_site=remote + access_mode=scnet` 的 SCnet 平台执行上下文；`execution_mode` 可以为空、`none` 或 `slurm`。当 `execution_mode=slurm` 时，该 HTTP 分支仍使用平台调度 API，不能声称已执行 `sbatch`。任务明确要求远端 `sbatch` 时，须使用已核实支持远端命令的 MCP 或获准 SSH 通道；能力不具备则返回具体缺口，不以 `bash run_job.slurm` 代替。

## Windows 通道顺序

Runsite 按 SCNet MCP、`scnet-chat`、SSH 选择兼容的远端 Slurm 目标。Runtime 根据回执执行当前通道，并记录失败证据。

1. 用当前会话实际可用的 MCP 接口上传作业脚本和输入，再交远端 Slurm 调度器执行。
2. 通道或能力明确不可用时，回传 `access_mode`、`submission_state=not_submitted`、作业关联标记和错误证据，由编排器续接 Runsite。训练的 OOM 或程序错误沿原记录处理。
3. Runsite 按原任务需求自动选择下一渠道并写回同一任务配置。编排器派发 Installer 对新目标重新预检，随后 Runtime 按新目标准备脚本和输入。
4. 提交结果未知时先在原 provider 按作业名和关联标记查证，沿用已找到的作业。查证未提交后才允许下一次尝试。
5. `scnet-chat` 同样按该规则把明确未提交的渠道故障交回 Runsite，下一渠道为 SSH。

MCP 训练按以下顺序处理：

1. 使用 Runsite 已确认的区域、分区、设备与工作目录，按 [作业资源解析](job-resource-resolution.md) 合并本次参数并完成 Installer 预检。
2. 生成与该参数一致的 `run_job.slurm`，按 [资源解析](job-resource-resolution.md) 挂接必要的容量守卫，将脚本及 sidecar 上传到目标目录并创建 `logs/`；按 `remote_input_manifest` 验证数据、完整 checkpoint、变换及配置在目标环境可读。
3. 工具确有远端命令能力时，在该目录通过生命周期预留的唯一作业名执行一次 `sbatch --parsable --job-name=<预留job_name> --comment=<marker> run_job.slurm`，按生命周期契约用 `identity.job_id` 保存原始 Slurm 回执及真实数字 ID，`sbatch --parsable` 返回集群时附 `cluster`；只有实际提供平台 ID 时才同时记录。提交结果未知先核查，不能立即换通道。
4. 平台调度 API 可提交脚本时，按实际 schema 提交生成的脚本并显式传入作业资源。若 API 只能发起普通远端命令，或任务明确要求 `sbatch` 但缺少相应能力，按未提交渠道失败处理。
5. 沿原 ID 查询状态和真实 stdout/stderr，终态后回收 checkpoint、配置、指标和日志。平台 ID 与 Slurm ID 分别记录；状态查询成功、提交成功不等于训练完成。代码故障交回业务 owner，连接故障保持原运行身份恢复。

以下配置交接仅适用于 `access_mode=scnet`。按 Runsite 回执设置 `ONESCIENCE_CONFIG_PATH` 后调用 `scnet-chat`。

命中以下平台动作时，向编排器返回 scnet-chat 依赖建议及结构化输入，由编排器正式派发；Runtime 不直接调用该技能：

- 作业提交、查询、删除、观察已有 `task_id`
- 文件列表、上传、下载、创建、删除、复制、移动、重命名
- 账户信息、余额、机时、作业统计
- 区域切换、队列查询、集群信息、缓存刷新
- 平台侧日志下载

runtime 在本通道中只负责：

- 判断是否应进入 SCnet 路由
- 准备要上传的测试文件、`run_job.slurm`、运行命令和目标目录
- 整理交接输入给 `scnet-chat`
- 消费 `scnet-chat` 返回的状态、日志、阻断与平台错误
- 把结果归一化为 runtime 输出

## SCnet Config Handoff

凡是通过 `scnet-chat` 提交新任务，必须先读取 `onescience.json.runtime.scnet` 并构造结构化交接。不要让 `scnet-chat` 根据缓存默认区域、默认队列或自然语言猜测提交目标。

必需字段：

- `scnet.region`
- `scnet.partition` 或兼容别名 `scnet.queue`
- `scnet.remote_work_dir` 或兼容别名 `scnet.work_dir`

可选资源字段：

- `scnet.nodes` / `scnet.nnode`
- `scnet.ppn`、`scnet.cpus_per_task`（按实际 provider 语义分别映射）
- `scnet.gpus_per_node`
- `scnet.dcus_per_node`
- `scnet.memory` / `scnet.job_mem`
- `scnet.time_limit` / `scnet.wall_time`
- `scnet.job_name`

资源先按 [作业资源解析](job-resource-resolution.md#scnet-归一) 合并本次需求与明确参数，目标仍取 `runtime.scnet`。同一结果用于 API 申请与脚本，不写回配置。

归一规则：

- `partition` 归一为 scnet-chat 的 `queue` / `--queue`。
- `remote_work_dir` 归一为 scnet-chat 的 `work_dir` / `--work-dir`。
- `time_limit` 归一为 `wall_time` / `--wall-time`。
- `memory` 归一为 `job_mem` / `--job-mem`。
- 若 `scnet.region` 存在，交接给 scnet-chat 时必须显式包含区域；可以先请求 `scnet-chat` 切换到该区域，或使用支持区域前缀的命令格式。
- 若 `runtime.scnet` 中缺少提交必需字段，立即转交 `onescience-runsite` 补齐配置，不能退回到 `runtime.cluster.*` 或 scnet-chat 默认值。

交接给 `scnet-chat` 的最小结构：

```json
{
  "config_source": "onescience.json.runtime.scnet",
  "region": "华东一区【昆山】",
  "queue": "comp",
  "work_dir": "~/oneskills-test/run01",
  "script_path": "~/oneskills-test/run01/run_job.slurm",
  "job_name": "run01",
  "resources": {
    "nnode": 1,
    "ppn": 2,
    "wall_time": "12:00:00"
  }
}
```

## Steps

1. 读取 `onescience.json.runtime.scnet`，归一 `region`、`partition`/`queue`、`remote_work_dir`/`work_dir` 和资源参数。
2. 先确定本地测试目录 `work_dir`，优先取 `runtime.script.work_dir`。
3. 用绑定的 Runsite 回执解析最终远端任务目录。`runtime.scnet.remote_work_dir` 保存同一目录。单独使用旧配置时沿用原目录语义。
4. 按任务输入清单同步相对路径。
5. 在远端任务目录中创建 `logs/` 并上传输入及脚本。
6. 按合并后的作业资源生成 `run_job.slurm`。准备与上传结束后统一提交。
7. 核验远端输入清单和脚本，确认所选队列可通过平台调度 API 执行已上传的脚本。
8. `direct` 模式在启用 Conda 时写入 `runtime.conda.activate_script`。 `overlay` 模式由平台实际运行账号执行[已验证的初始化片段](overlay/environment.md)。确认平台可传入同一启动脚本后再提交。
9. 托管作业使用生命周期工具预留。取得 `backend_action_permitted=true` 后，经平台 Slurm 调度 API 提交脚本和合并后的资源参数，保存回执。平台接受脚本命令形式时，资源始终由调度 API 显式申请，调度器分配后才执行脚本。状态和产物使用同一作业 ID。
10. 将远端作业日志下载到已绑定的本地日志目录，回执用 `local_log_dir` 返回实际路径。
11. 若发现是 `scnet.region`、`scnet.partition`、`scnet.remote_work_dir` 错误，上传根目录错误、入口路径不对、任务清单不完整、cluster/resource 字段错误等配置问题，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
12. 若平台侧证据指向环境问题，例如解释器不存在、缺包、OneScience/torch 不可用或分布式运行时未就绪，暂停当前执行尝试并向编排器返回 Installer 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。installer verify 成功后回到 `preflight` 并继续原测试任务。

## Upload Example

### 本地目录 `tests/run01`

- 本地：`tests/run01/code/train.py`
- 远端：`~/oneskills-test/run01/code/train.py`
- 本地：`tests/run01/run_job.slurm`
- 远端：`~/oneskills-test/run01/run_job.slurm`

### 通过 scnet-chat 执行

```text
调用 scnet-chat：
1. 使用 onescience.json.runtime.scnet.region 选择区域
2. 创建远端目录 ~/oneskills-test/run01/
3. 上传 tests/run01/ 下所有文件，保持相对路径
4. 使用 onescience.json.runtime.scnet.partition 作为 --queue 提交 run_job.slurm
5. 查询 task_id
6. 下载日志到 tests/run01/logs/
```

## Output

至少产出：

- `config_source`
- `region`
- `partition` 或 `queue`
- `submission_state`
- `execution_state`
- `task_id`
- `status_source`
- `log_state`
- `log_readiness`
- `local_log_dir`
- `synced_logs`
- `sync_status`
- `evidence.execute`

## Rules

- 不要在 runtime2 内重复实现 SCnet 平台工作流。
- 不要把平台侧连接中断、服务不可用或日志未就绪误判成业务代码失败。
- 排队阶段日志占位内容不算真实日志，应返回 `log_readiness=not_ready`。
- 自动委托 runsite/installer 成功解除阻断后，不要把修复结果作为最终输出；必须恢复 runtime 阶段并重新尝试执行原测试任务，且保持 SCnet 远程执行边界。

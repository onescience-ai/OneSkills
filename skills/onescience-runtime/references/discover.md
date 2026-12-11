# Discover

每个 runtime 任务都先读取本文件。

## Steps

1. 先读取 Runsite 回执 `config_path` 绑定的任务配置。
2. 核对编排器绑定的 Runsite 正式校验回执；无适用证据时返回站点校验依赖，由编排器派发，不自行加载或执行其他技能。
   - 新作业使用 Runsite 站点回执及 `config_path`，已有作业使用作业记录绑定的通道。
   - 配置缺失、不完整或目标变化时，由编排器派发 Runsite，按回执续接。
   - Runsite 选站或回退后，重新读取回执绑定的任务配置。
3. 读取 `runtime.execution_profile` 中以下字段：
   - `run_site`
   - `execution_mode`
   - `access_mode`
   - `execution_channel`（仅作对照证据）
4. 对三元组做有限归一：
   - `run_site` 只接受 `local` 或 `remote`
   - `execution_mode=slurm` 表示走调度执行
   - `execution_mode` 为空、`none`、`None` 或 `null` 时，视为非调度直接执行
   - `access_mode=scnet` 表示 SCnet 平台接入
   - `access_mode=ssh` 表示 SSH 接入
   - `access_mode=mcp` 使用 SCNet MCP，`access_mode=scnet` 使用 `scnet-chat`。换通道时由编排器按当前工作流续接 Runsite。
   - `run_site=local` 且 `access_mode` 为空、缺失、`none`、`None` 或 `null` 时，视为本地访问路径
   - 兼容旧写法时，只把它们归一到上述语义，不反向用旧字段驱动 routing
   - `onescience.json` 缺失时先委托 `onescience-runsite`；`runtime.conda` 缺失则留给后续 preflight 再委托 `onescience-installer`
5. 用归一后的三元组派生 `execution_channel`：
   - `(local, none, empty)` -> `local_direct`
   - `(local, slurm, empty)` -> `local_slurm`
   - `(remote, none, ssh)` -> `ssh_direct`
   - `(remote, slurm, ssh)` -> `ssh_slurm`
   - `(remote, none, scnet)` -> `scnet_mcp`
   - `(remote, slurm, scnet)` -> `scnet_mcp`；SCnet 平台提交仍委托 `scnet-chat`，`execution_mode=slurm` 只表示需要消费队列/资源字段
   - `(remote, none, mcp)` -> `scnet_mcp`
   - `(remote, slurm, mcp)` -> `scnet_mcp`
6. 若 runsite 校验完成后，`onescience.json` 仍缺失、关键字段为空、归一后仍无法派生通道：
   - 说明 runsite 未能产出可复用配置，或当前配置仍存在真实阻断。
   - `blocking_reason=missing_runtime_config` / `unsupported_execution_tuple` / `config_tuple_conflict`
   - Runsite 返回真实配置或能力缺口时，交回阻断证据。
7. 读取用户意图与上游 handoff，只把 Host、partition、region、queue、accelerator、module、conda、path 等视为语义环境线索，不直接视为已确认环境事实。
   - 若后续会走 `scnet-chat` 提交任务，`region`、`partition`/`queue`、`remote_work_dir`/`work_dir` 的最终来源必须是 `onescience.json.runtime.scnet`，不要把自然语言中的区域名或队列名直接当成已确认提交目标。
8. 收集本阶段的最小输出，供 preflight 使用。

## Output

discover 至少产出：

- `run_site`
- `execution_mode`
- `access_mode`
- `execution_channel`
- `submission_target_candidates`
- `semantic_environment_hints`
- `missing_facts`
- `evidence.discovery`

## Rules

- 不要让旧的 `execution_channel` 反向覆盖三元组 routing。
- 不要跳过 runsite 校验而直接信任历史 `onescience.json`；discover 的第一优先级是先让 `onescience-runsite` 校验当前运行站点配置。
- 不要在 discover 阶段执行安装、提交或真实业务运行。
- 不要把用户语义中的环境线索直接升级为最终提交目标。
- discover 只回答“走哪条链路、目前缺什么事实”。最终能否执行由 preflight 判定。
- `next_action=onescience-runsite` 是给编排器的依赖建议，不是已派发记录或用户确认提示。
- `onescience-runsite` 成功解除配置阻断或完成校验后，不要以配置完成作为最终输出；必须回到 runtime 继续 `discover -> preflight -> execute -> diagnose`。

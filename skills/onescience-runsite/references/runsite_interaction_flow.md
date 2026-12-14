# 训练与推理自动选站

本流程用于已获准执行的训练和推理。Runsite 使用任务目录、站点约束、`resource_requirements` 和作业参数判定通道。 [训练交接](../../onescience-orchestrator/references/model_training_handoff.md) · [推理交接](../../onescience-infer/references/phase_6_execution.md#runtime-交接)

| 字段 | 决定的事项 |
|---|---|
| `accelerator_kind`、`partition` | 使用哪种加速卡、哪个分区 |
| `execution_mode` | 通过 Slurm 调度（`slurm`）或在目标站点直跑（`null`） |
| `environment_mode` | 使用个人 Overlay（`overlay`）或直接安装环境（`direct`） |

例如，DCU Slurm 作业的 `accelerator_kind=dcu` 和 `execution_mode=slurm` 可以搭配任一站点支持的环境模式。

| 当前部署 | 执行方式 |
|---|---|
| Windows 本地 | 依次尝试 SCNet MCP、`scnet-chat`、SSH 提交远端 Slurm 作业 |
| Linux 上用户明确要求本地 CPU 直跑 | 核对 CPU 与内存要求，保存本地站点配置与回执 |
| Linux 工作站、登录节点或计算节点 | 当前进程可使用的卡型、卡数、每卡显存、CPU 和内存满足单节点需求时直接执行 |
| Linux 本地无法直跑，或明确要求 Slurm | 用 `sbatch` 和 `sinfo` 核实当前集群与兼容分区。从本地任务目录提交，当前集群没有兼容目标时根据站点约束解析远端 Slurm |

本地结果区分物理设备、已验证的当前分配和可用显存。设备工具报告的显存按单位转换，物理探测结果留作证据。Slurm 查询无法确认当前作业主机时保留不确定状态和查询缺口。

自动探测先查 DCU，得到可见设备记录即结束设备探测；查不到 DCU 时才查 NVIDIA。显式卡型只探测对应后端。发现设备后按当前进程或已确认的 Slurm 分配核对容量，容量不足时按任务兼容性查 Slurm 分区。进入预检后，由 Installer 在实际运行环境验证框架能访问并使用目标设备。

Runsite 从交接中的 `user_cpu_request` 核对 CPU 选择的来源。用户明确要求本地 CPU 直跑时，编排器传 `local_cpu`、`run_site: local` 和 `accelerator_kind: cpu`。用户只指定 CPU 或明确要求 Slurm 时，按 CPU 要求选 Slurm 分区。缺少用户 CPU 指定时，自动选站忽略任何预填的 CPU 设备选择，并保留已有 CPU 核数与主机内存需求。任务规模、模型兼容性和硬件探测结果各自作为资源判断依据。 [用户要求交接](../../onescience-orchestrator/references/execution_handoff_contract.md#执行站点与环境交接)

```bash
python3 skills/onescience-runsite/scripts/runsite_config.py auto --task-dir <任务目录> --input <站点输入JSON>
```

Windows 可使用 `python`。训练或推理选站使用 `--input`。`--inspect` 用于单独查看只读站点事实。

1. 以任务目录和算力需求运行 `runsite_config.py auto`。本地走 Slurm 节点、分区与当前分配的只读查询。选定站点后收集兼容队列和已知 CPU、主机内存规则，节点占用情况由 Runtime 在提交前查询。远端原生 Slurm 使用所选 SSH 站点的对应结果。
2. 需要远端时，`next_action=probe_remote` 表示继续当前 `access_mode`。先使用会话实际可用的 SCNet MCP 只读接口查询用户可用的 Slurm 集群、队列、设备和远端目录。未提供工具或接口明确不可用时标为 `unavailable`。完成探测时标为 `checked` 并送回 `auto`。
3. MCP 无兼容目标时，由编排器派发 `scnet-chat` 查询集群、队列和设备。复用已有 SCNet 账号与项目配置。两种平台方式无兼容目标时，`auto` 进入 SSH 分支。
4. `auto --input` 将请求及结果分别保存在任务目录的 `.onescience/runsite_request.json` 和 `.onescience/runsite_result.json`。按回执处理[环境选择](#环境选择)。收到 `status=success` 后运行 `auto --task-dir <任务目录> --verify`，核对 `.onescience/onescience.json` 与请求、回执一致，再进入环境验证与资源准备。中断后用保存的请求重跑 `auto --input`，由 Runsite 重新核实站点并补回执。登录节点和计算节点使用当前环境中的任务目录。`resolve_training_requirements` 由编排器续接 Compute Planner。`blocked` 时回传证据和缺项。

在目标资源准备和入口预检前选站，把目标运行目录和 `shared_roots` 交给资源准备。数据与模型根分别按目标站点显式配置、目标环境、对应站点默认值解析。回执记录路径、来源和目标身份。本地挂载 OneStore 时使用 `assets/runsite_profiles/onestore.json`。SSH 可从站点连接配置或远端环境取得。平台候选可带同一目标的 `env_vars`、`target_env`、`default_env_vars`。

平台探测按 `provider_status.mcp` 和 `provider_status.scnet` 分别记录 `checked` 或 `unavailable`，以对应通道的实际能力和查询结果为依据。尚未核对的通道省略该项。`remote_candidates[]` 中每项含 `access_mode`、`available`、`slurm`、`source`、`target_identity`、`partitions`，可附站点工作根 `base_dir` 和该平台账号的家目录 `home_dir`，以及 `cpu_arch`、`modules`、站点 `cluster` 默认值及 `scnet` 连接配置。平台身份使用 `kind=scnet`、`region`、`cluster`。分区包含 `partition`、`gpu_type`，已测得时附 `nodes`、`gpus_per_node`、`device_memory_gib`。收到 `probe_remote` 且 `missing_fields` 含 `home_dir` 时，由同一平台通道按目标身份查询真实家目录。如通道无法解析家目录或提供绝对工作根，将该目标标为不可用后继续选站。

回执中的 `local_slurm_queries` 保留本地 Slurm 命令的结果。结合 `local_selection_reason` 判断本地候选未确认的原因。`unsupported_request_fields` 列出识别到的无效约束字段。站点约束用 `run_site` 表达，CPU 意图用上面的用户请求字段表达。

## 环境选择

新执行默认使用 Overlay。只有用户明确指定 `environment_mode=direct` 时进入直接安装。Runsite 根据[选定站点的 Overlay 配置](overlay/environment.md)绑定已选定的 Base、有效首选 Base 或唯一可用 Base。多个 Base 可用且仍待用户选择时，编排器按 `choose_base_environment` 回执弹出单选，并把选中的 `base_environment` 加入原请求重新运行 `auto --input`。没有可用 Overlay Base 时，按 `resolve_environment_profiles` 补齐站点能力。环境验证和安装使用选站验证通过后的回执。 [编排交接](../../onescience-orchestrator/references/execution_handoff_contract.md#执行站点与环境交接)

## SSH 连接弹窗

当 `next_action=choose_remote_target` 时，弹窗选择工作台。平台目标的 `target_identity` 传为 `selected_remote_target`，SSH 别名传为 `selected_ssh_host`。已有配置、唯一合适站点或唯一推荐站点可自动复用。收到 `ask_ssh_connection` 时，按回执只收集连接所缺的字段。 [SSH 连接信息](remote_runsite.md#ssh-连接信息)

把用户提交的字段作为 `ssh_connection` 传回 `auto`。连接失败时显示回执的原因并允许修正。验证通过后由 Runsite 自动选择 Slurm 分区并写入最终工作目录。原任务续接同一份已提交的连接信息。

连接密钥从已有配置或受保护的输入取得。远端新任务优先使用明确配置的站点工作根，缺省为目标用户的 `$HOME/workspace`。SSH 请求通过 `ssh_connection.remote_work_dir` 指定工作根。选站拼接一次 `task_name`，缺省取本地任务目录名，将最终目录写入 `execution_target.remote_work_dir` 和目标配置。同一目标续跑沿用已绑定目录。需要为已绑定任务显式重选 SSH 目录时，在选站请求中同时提交新的工作根和 `rebind_remote_directory: true`，完成后从后续续跑请求中移除该标志。旧配置中来源未记载的未绑定路径仍作为兼容工作根，可以用选站请求中的工作根覆盖。

渠道失败后，把 Runtime 回执加入 `submission_failures[]` 并带原需求续接 Runsite。每项携带 `access_mode`、`submission_state` 及原尝试的关联标记。Runsite 按 `not_submitted` 排除该通道。结果未知时返回 `observe_original_submission`，由 Runtime 沿原通道查证。


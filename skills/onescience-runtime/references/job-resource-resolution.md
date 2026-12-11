# 作业资源解析

本地和 SSH Slurm 的新作业按下文「提交前选择原生 Slurm 队列」执行 `prepare_slurm_job.py`。已选定队列的单次资源合并也可使用 `resolve_job_resources.py --input <work_dir>/job_resource_input.json`。输入与结果保存在本次工作目录。

| 输入 | 来源与语义 |
|---|---|
| `cluster` | 从当前已选站点提取 `partition,nodes,gpus_per_node,gpu_type,ntasks_per_node,cpus_per_task,memory,time_limit`；不传其它配置字段 |
| `target_identity` | Runsite 确认的目标：本地/SSH 用 `{"kind":"local|ssh","host":"实际主机"}`；SCNet 用 `{"kind":"scnet","region":"区域","cluster":"集群ID"}`，可附主机；不含密钥 |
| `default_fields` | 有明确来源证明属于站点默认值的字段名；缺省为空，来源不明的配置受保护 |
| `resource_requirements.slurm` | 算力专家绑定实际入口的节点/卡/task/CPU/主机内存/时长估算，不含站点选择 |
| `resource_requirements.device_memory_gib` | 每卡所需显存，含峰值及约定余量，不进入 `--mem` |
| `job_resources` | 当前作业明确参数，采用上述 Slurm 字段名 |
| `user_limits` | 节点/卡/task/CPU/主机内存/时长上限，沿用相同字段和单位 |
| `site_facts` | `target_identity,scope,source,partition,gpu_type,device_memory_gib,limits`；必须来自已选目标，记录事实的时间与目标身份 |

`scope` 仅接受 `target_partition|target_node|allocation|target_process` 作为目标容量证据，其 `target_identity` 必须与本次选定目标完整一致，且 `partition`、加速任务的 `gpu_type` 必须与申请一致；缺身份或跨站点事实保留待验，不用于放行容量/站点限制。登录/提交机事实不能替代目标事实。内存使用正的 Slurm 单位（无后缀为 MiB），时限为 `[days-]HH:MM:SS`。

合并顺序：明确作业参数 > 受保护配置 > 估算 > 站点默认值。固定拓扑与绑定估算不一致、需求超过明确参数或预算/目标上限时输出 `conflict`；缺字段输出 `incomplete`。不截小需求或变更训练并行策略来绕过冲突。

消费结果：

1. 只有 `status=resolved` 才获得完整 `job_cluster`；其它状态交回对应 owner 补齐或协调。
2. `pending_checks` 不能当就绪证据，优先交 Installer 补证。仅 `target_device_memory_unverified` 可在 Installer 确认目标已有 CUDA/HIP PyTorch 探测接口后延后；站点身份/限制待验不得延后。渲染模板后执行 `python <runtime>/scripts/job_resource_guard.py attach --input <资源解析结果.json> --script <work_dir>/run_job.slurm`，按需用 `--python` 指定目标解释器。工具在原模板入口标记前插入失败即退出的守卫，输出脚本/配置散列；单节点检查当前可见卡数及每卡可用显存，多节点经 srun 每节点检查。
3. Runtime 将同一 `job_cluster` 映射到模板 `cluster.*`。守卫脚本与 JSON sidecar 随作业上传并进入输入清单。多节点要求各节点可见同一目录且 srun 可用。提交输入传 `resource_resolution_path`，生命周期工具核对所选队列与脚本一致。设备检查及训练使用同一模块、解释器和启动路径。输出记录最终值、来源、待验处理及目标侧守卫日志。

## SCNet 归一

`access_mode=mcp` 使用 Runsite 已绑定的平台区域、分区、设备和资源默认值；按真实 MCP schema 转成上述字段后解析，再映射回该工具支持的请求，保留绑定身份。

`access_mode=scnet` 的目标只取 `runtime.scnet`，不能从 `runtime.cluster` 补队列或区域。资源可归一为 `nodes/nnode`、`memory/job_mem`、`time_limit/wall_time`；`dcus_per_node` 只有在 DCU 目标已确认时映射为加速器数。`ppn` 的语义以 provider 为准，不自动等同于 `cpus_per_task`。将同一合并结果映射到 provider 资源请求和脚本，不能只更新脚本而保持 API 的旧资源值。

## 输入与完成

`remote_input_manifest` 逐项核验代码、配置、数据、checkpoint/分片及变换状态的远端路径、身份、可读性与传输结果；未就绪不提交。通过共享挂载或已有目标文件复用时，不重复上传。目标事实、输入路径或入口变化需重新预检。

本地直跑也消费训练需求，Installer 核验当前进程有效设备、可用显存/主机内存、CPU 与后端。不足或未知时返回事实，由 Runsite 按既定策略确定站点；Runtime 不自行切至 SCNet。
## 提交前选择原生 Slurm 队列

本地和 SSH Slurm 的新尝试，从任务目录的 `.onescience/onescience.json` 读取候选队列及 `runtime.conda`。在提交前调用下面的入口，输入沿用本节的资源解析对象。DCU 可同时传 `--script run_job.slurm --entry <训练入口>`，入口有参数时逐项传 `--entry-arg`。

```sh
python3 scripts/prepare_slurm_job.py --task-dir <任务目录> --input <资源请求JSON>
```

- `next_action=onescience-runsite` 时，将缺失的任务配置或站点回执交编排器派发 Runsite。返回后继续原步骤。
- `next_action=onescience-installer` 时，将缺失的 `runtime.conda` 交编排器派发 Installer，写回同一任务配置后重新读取。
- `next_action=choose_slurm_partition` 时，候选队列满足请求但可用于此作业的节点当前不足。将 `candidates` 交编排器弹出队列选择。用户选定后加 `--selected-partition <队列>` 恢复，提交该队列等待调度。保留原任务、步骤、尝试与资源需求。
- `status=resolved` 时，将 JSON 保存到当前步骤的 `resource_resolution_path`，用其中的单个 `job_cluster` 渲染或核对脚本。按现有生命周期提交。实时资源查询失败或静态资源冲突时，按返回的 `reason` 处理。

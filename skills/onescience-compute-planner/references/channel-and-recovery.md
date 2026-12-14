# 运行通道与可恢复性

按 `runtime.execution_profile` 中的 `run_site`、`execution_mode` 和 `access_mode` 比较候选通道。使用 Runsite 回执提供的站点与队列事实，在计划中记录每个候选的资源、适用条件和待补证据。 [运行通道说明](../../onescience-runtime/SKILL.md) · [执行站点契约](../../onescience-runsite/references/runsite_contract.md)

| 通道 | 规划要点 |
|---|---|
| `local_direct` | 本机入口、数据和资源都足够，任务可由当前进程或现有本地运行机制跟踪。 |
| `local_slurm` | 按候选队列的时限、CPU、内存、GRES 和配额计算可行组合，记录入口和数据的可见性要求。 |
| `ssh_direct` | 已确认远端 SSH 目标及可用设备，关注环境初始化、远端工作目录、断线时的进程/退出凭据。 |
| `ssh_slurm` | 按远端候选队列计算资源，记录共享文件系统、产物回收路径和通信要求。 |
| `scnet_mcp` | 沿现有 `scnet` 或 `mcp` 访问规则。记录原绑定区域/队列与作业标识，状态、取消和文件回收以实际通道可用性为准。 |

## 按候选队列计算资源

1. 先应用用户限定的站点、设备、预算和数据访问范围。逐条读取 `onescience.json.runtime.cluster` 的队列配置，`gpu_type` 随该队列条目读取。使用对应分区的 Runsite 事实和资源限制。
2. 按任务拓扑计算节点数、每节点卡数、每节点 task 数和 `cpus_per_task`，分开计算每节点主机内存、每卡显存和作业时限。若队列有每 CPU 主机内存上限，先用请求的每节点内存除以上限并向上取整，得到该内存请求所需的最少每节点 CPU 数。再按每节点 task 数向上换算每 task 的 CPU 下限，同时考虑任务自身的 CPU 需求。若队列还有每节点内存上限，两项限制都要满足。
3. 输出每个候选的资源组合、依据、冲突和缺失的队列事实。记录框架、ABI、扩展和设备后端要求。多节点同时记录启动器、每节点 rank、设备绑定、Rendezvous、共享 checkpoint 和通信后端要求，随计划交接给下游核验。 [Slurm 资源参数](https://slurm.schedmd.com/sbatch.html)

## 恢复决策

- 已提交或提交状态不确定时，先通过原通道和已保存身份查询。只有核实旧作业和实际权限后才建议下一次尝试。
- 配置与依赖故障提出所需的站点核验或环境修复产物。OOM 核对日志后只规划符合模型语义的资源调整；microbatch 改动涉及有效 batch 或学习配置时列出训练语义复核依赖。代码或科学异常分别记录所需修复/专业判断，不指定承接技能，由编排器组织。
- 抢占或超时的恢复依赖已成功写入并可达的业务 checkpoint、兼容的配置及分片、剩余预算和目标通道能力。把 checkpoint 周期、退出状态来源、日志/产物路径以及重试许可写清楚。无兼容 checkpoint 时，是否重头运行由编排按剩余预算和用户范围判断。 [SkyPilot Managed Jobs](https://docs.skypilot.ai/en/latest/examples/managed-jobs.html) · [Slurm 作业记账](https://slurm.schedmd.com/sacct.html)

## Runtime bundle

`runtime_contract` 放入目标阶段的 `detail_bundle`。按情况设置 `execution_profile_candidates`、`entrypoint`、`resource_requirements`、`budget`、`measurement_plan`、`readiness_requirements`、`recovery` 和 `evidence`。这些是建议的 payload 键，由编排翻译成当前 executor 的输入字段。runsite/installer 已交回充分证据时复用它，避免插入重复步骤。

需生成 Slurm 申请时，按 [作业资源契约](../../onescience-runtime/references/contract.md#slurm-作业资源) 填写 `resource_requirements.slurm`。节点和卡数沿用训练并行策略；主机内存与每卡显存分开估算。估算不代表站点配额，缺证据的值留空。

| 情形 | 期望决策 |
|---|---|
| 用户允许在本地 CPU 上执行的短任务 | 给出本地候选及 CPU、内存和时长的估算依据，由 Runsite 核验。设备未指定时，主机 CPU 与内存估算仍可交接给自动选站。 |
| 单设备容量不足 | 给出峰值依据，比较任务允许的 microbatch、资源提升或分片，先校准承重假设。 |
| 多节点 | 按队列容量计算节点、卡数及 rank 拓扑，并记录目标通信要求。 |
| CUDA 专有扩展、目标却是 DCU | 保留目标限制，绑定实际兼容性证据或待验证条件，报告阻塞的执行阶段。 |
| 队列抢占 | 先核验旧 ID 与真实终态、业务 checkpoint 和剩余预算，再建议受控恢复。 |

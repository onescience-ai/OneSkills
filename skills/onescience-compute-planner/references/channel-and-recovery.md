# 运行通道与可恢复性

核对目标任务当前可用的 `runtime.execution_profile`。记录 `run_site`、`execution_mode` 和 `access_mode` 三元组，由 runtime 按当前契约派生通道。下面的映射用于比较，实际目标经 runsite 确认，目标环境经 installer 预检。 [运行通道说明](../../onescience-runtime/SKILL.md) · [执行站点契约](../../onescience-runsite/references/runsite_contract.md)

| 通道 | 规划要点 |
|---|---|
| `local_direct` | 本机入口、数据和资源都足够，任务可由当前进程或现有本地运行机制跟踪。 |
| `local_slurm` | 站点存在 Slurm 调度，执行脚本与数据可见，依目标队列确认 walltime、内存、GRES 与配额。 |
| `ssh_direct` | 已确认远端 SSH 目标及可用设备，关注环境初始化、远端工作目录、断线时的进程/退出凭据。 |
| `ssh_slurm` | 已确认远端 SSH 和 Slurm，检查共享文件系统、回收路径、调度状态和通信能力。 |
| `scnet_mcp` | 沿现有 `scnet` 或 `mcp` 访问规则。记录原绑定区域/队列与作业标识，状态、取消和文件回收以实际通道可用性为准。 |

比较候选时先应用用户约束和数据访问边界。GPU 与 DCU 分别核对框架、后端、内核扩展、ABI 和通信库，硬件可见不代表模型入口可跑。多节点再校验启动器、每节点 rank、设备绑定、Rendezvous、共享 checkpoint 及目标通信后端。用户限定的远端范围、设备或预算发生变化时，反馈 `conflicts` 给 orchestrator。 [Slurm 资源参数](https://slurm.schedmd.com/sbatch.html) · [Installer 预检](../../onescience-installer/references/preflight-validation.md)

## 恢复决策

- 已提交或提交状态不确定时，先通过原通道和已保存身份查询。只有核实旧作业和实际权限后才建议下一次尝试。
- 配置与依赖故障提出所需的站点核验或环境修复产物。OOM 核对日志后只规划符合模型语义的资源调整；microbatch 改动涉及有效 batch 或学习配置时列出训练语义复核依赖。代码或科学异常分别记录所需修复/专业判断，不指定承接技能，由编排器组织。
- 抢占或超时的恢复依赖已成功写入并可达的业务 checkpoint、兼容的配置及分片、剩余预算和目标通道能力。把 checkpoint 周期、退出状态来源、日志/产物路径以及重试许可写清楚。无兼容 checkpoint 时，是否重头运行由编排按剩余预算和用户范围判断。 [SkyPilot Managed Jobs](https://docs.skypilot.ai/en/latest/examples/managed-jobs.html) · [Slurm 作业记账](https://slurm.schedmd.com/sacct.html)

## Runtime bundle

`runtime_contract` 放入目标阶段的 `detail_bundle`。按情况设置 `execution_profile_candidates`、`entrypoint`、`resource_requirements`、`budget`、`measurement_plan`、`readiness_requirements`、`recovery` 和 `evidence`。这些是建议的 payload 键，由编排翻译成当前 executor 的输入字段。runsite/installer 已交回充分证据时复用它，避免插入重复步骤。

需生成 Slurm 申请时，按 [作业资源契约](../../onescience-runtime/references/contract.md#slurm-作业资源) 填写 `resource_requirements.slurm`。节点和卡数沿用训练并行策略；主机内存与每卡显存分开估算。估算不代表站点配额，缺证据的值留空。

| 情形 | 期望决策 |
|---|---|
| 本地 CPU 能完成的短任务 | 给出本地候选，仅保留已有执行的必要预检。 |
| 单设备容量不足 | 给出峰值依据，比较任务允许的 microbatch、资源提升或分片，先校准承重假设。 |
| 多节点 | 把拓扑及目标通信预检置于真正提交之前。 |
| CUDA 专有扩展、目标却是 DCU | 保留目标限制，绑定实际兼容性证据或待验证条件，报告阻塞的执行阶段。 |
| 队列抢占 | 先核验旧 ID 与真实终态、业务 checkpoint 和剩余预算，再建议受控恢复。 |

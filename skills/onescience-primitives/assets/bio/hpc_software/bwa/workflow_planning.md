# description

按参考与读长条件选择 BWA-GASAL2 的读段比对路线。

# when_to_use

有匹配的参考索引与适用 FASTQ，需要 SAM 或验证对应 DCU 构建。

# inputs

参考序列及配套索引、FASTQ、读长假设与后续 SAM 检查要求。

# outputs

本次 SAM、日志与可选时序记录。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确认任务是比对而非变异调用。
2. 检查索引、参考和 FASTQ。
3. 预检并授权运行，按本次日志与 SAM 验收。

# constraints

源入口不建索引、不负责完整 FASTQ 质检，且只验证单 DCU。

# next_phase_recommendation

进入下游分析前，按任务要求另做比对质量和参考一致性检查。

# fallback

缺索引时先准备正确的索引；读长约定不成立时不强行沿用默认参数。

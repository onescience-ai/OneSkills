# description

区分 RELION 基础图像工具可用性和完整 GPU 冷冻电镜任务。

# when_to_use

需要操作已有 MRC/MRCS 或验证基础图像工具；不能用于证明是否能做 GPU 重构。

# inputs

图像/图像栈、预期操作与输出、可用包与分区。

# outputs

新的图像文件、本次日志和有限的可用性结论。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确认目标是基础图像操作。
2. 验证输入结构和包，保留原始图像。
3. 授权运行并检查新图像及日志。

# constraints

作业的 DCU 资源预留与 CPU 实际执行不能混淆。

# next_phase_recommendation

精修、重构或运动校正另准备完整输入、执行路线和独立判据。

# fallback

如果用户要 GPU 验证但未提供对应算例，只能报告当前覆盖范围和缺失项。

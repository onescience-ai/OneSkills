# description

将体相初始化与下游电子结构求解分开规划。

# when_to_use

目标是按 ABACUS 输入约定生成初始化任务，而不是直接求能量或完整主动学习。

# inputs

初始化 JSON、结构、松弛模板、赝势、隔离 Python 与执行权限。

# outputs

已为本次任务生成的 ABACUS 输入目录及运行日志。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确认目标只到初始化。
2. 校验铝结构和输入模板，派生固定阶段配置。
3. 预检并授权运行，检查目录树和结构。
4. 需要物理结果时另行交接到 ABACUS。

# constraints

本入口的固定阶段和铝示例不能替代通用生产配置，无 GPU 验证结论。

# next_phase_recommendation

交接前核对生成结构、引用的赝势和下游算例参数；下游求解独立验收。

# fallback

对超出铝示例或第一阶段的任务标记需重新配置，不用本算例的结果推断。

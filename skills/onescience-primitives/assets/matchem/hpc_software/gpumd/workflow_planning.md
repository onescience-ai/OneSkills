# description

把 GPUMD 现成势的执行路线与势训练任务分开。

# when_to_use

有结构和可用 NEP 势，需要最小化或动力学，或验证 GPUMD 构建。

# inputs

结构、势参数、`run.in`、环境和资源，及目标序列。

# outputs

诊断日志和热力学时间序列等按设置生成的产物。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确认目标不是训练。
2. 核查元素和势路径，保持工作目录布局。
3. 预检、获授权后执行，检查本次结果。

# constraints

源默认只覆盖最小化与一步运行；当前单 DCU 路线不验证性能或规模。

# next_phase_recommendation

生产模拟需另核查势适用域、最小化和积分设置及采样长度。

# fallback

无适用势时返回数据准备或势选择，不替换为无证据的通用势。

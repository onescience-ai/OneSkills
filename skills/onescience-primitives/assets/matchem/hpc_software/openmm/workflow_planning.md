# description

先确定 OpenMM 的分子模型和 API 输入，再选择可验证的执行平台。

# when_to_use

需要可编程的分子模拟，或验证当前 OpenMM HIP 环境。

# inputs

体系、力、初始位置、积分器、执行平台和隔离解释器。

# outputs

默认示例势能与设备证据；自有脚本按事先约定的日志或产物验收。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 明确用内建示例还是自有 API 脚本。
2. 核对单位、依赖、wheel 和平台。
3. 预检、授权运行并检查本次数据。

# constraints

当前包和适配器只覆盖单节点单 DCU；自有脚本平台不能从资源申请推断。

# next_phase_recommendation

扩大体系时为实际力场、步长、采样和输出设置独立验证。

# fallback

缺 HIP 路线证据时报告范围受限，不把 CPU 结果记作 HIP 验证。

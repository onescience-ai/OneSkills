# description

先用带标签水构型验证 DeepMD-kit 的 PyTorch 训练路径，再计划独立训练和评估。

# when_to_use

任务需要从构型与能量/力标签学习势，或只需验证 DCU 训练依赖。

# inputs

符合布局的构型和标签、训练控制、后端和隔离 Python 环境。

# outputs

两步冒烟的曲线与 checkpoint，或未通过的输入、依赖及阶段说明。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 区分软件可用性和正式势训练目标。
2. 核对标签与元素映射，暂存示例并预检后端。
3. 授权后运行并检查设备、曲线与模型产物。
4. 独立设计数据划分和误差指标，再进入科研训练。

# constraints

当前算例的训练及验证复用数据，不能评估泛化；只覆盖指定 DAS/DTK 环境。

# next_phase_recommendation

正式任务需可靠独立验证集，检查能量/力误差和目标应用中的稳定性，再选择部署格式。

# fallback

缺少支持的 wheel、DAS 或有效标签时停止并标记阻断，不以其它环境的日志替代。

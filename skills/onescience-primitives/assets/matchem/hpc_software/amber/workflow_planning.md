# description

将 AMBER 输入准备、PMEMD 动力学和结果/续跑检查分开。

# when_to_use

已有相符的拓扑、控制及初始状态，目标是运行 AMBER 或验证指定 HIP 构建。

# inputs

拓扑、坐标或重启、控制文件、目标步数、资源和授权。

# outputs

运行日志与重启状态；轨迹按配置交付。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 核对三类输入及短程验证范围。
2. 验证真实二进制和依赖，使用单 DCU 路线。
3. 获授权后运行并核查进度和重启产物。

# constraints

源验收固定对应 20 步；其它体系、AmberTools 或生产模拟各自定义条件。

# next_phase_recommendation

正式任务先明确最小化、平衡和生产阶段及续跑方式。

# fallback

缺合法包或运行库就停在准备阶段；不能用包内参考 `mdout` 充当本次证据。

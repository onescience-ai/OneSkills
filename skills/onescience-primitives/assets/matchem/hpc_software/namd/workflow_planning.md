# description

按已准备的生物分子体系选择 NAMD 配置和单节点运行路线。

# when_to_use

已有相符 PDB、PSF、力场与运行配置，需要 NAMD 动力学或短程验证。

# inputs

结构、拓扑、力场、运行配置、输出目标和匹配的 MPI 构建。

# outputs

本次 MD 日志及配置要求的轨迹或续跑文件。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 核查结构与文件引用。
2. 固定独立工作目录，预检正确 MPI。
3. 授权后执行，按配置判定终态和产物。

# constraints

源路线是 `namd2` 的特定构建和单 DCU，不能外推到其它 Charm++ 运行形态。

# next_phase_recommendation

只有按生产条件完成并验证所需采样后，才用相应轨迹做分析。

# fallback

包或 ABI 不符时停止该路线；不要以更改平台或原始算例作为隐式补救。

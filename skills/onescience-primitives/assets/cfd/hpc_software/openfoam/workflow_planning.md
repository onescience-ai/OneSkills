# description

按目标流动模型分阶段组织 OpenFOAM 的建网格和求解。

# when_to_use

目标与源 cavity 的不可压缩瞬态求解路线匹配，或需要独立验证网格与求解程序。

# inputs

物理域、网格、初始/边界场、物性、时间与离散控制，及包与集群资源。

# outputs

新网格、目标时间的速度与压力场，以及两阶段诊断。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 按物理对象选择求解器。
2. 核对网格 patch 和对应边界条件。
3. 预检并在授权后建网格、求解。
4. 核对本次网格与目标时刻文件，再判断能否分析。

# constraints

源脚本只验收特定 cavity 路线；指定不同方程、时间或并行规模需另选方案。

# next_phase_recommendation

科研任务需根据目标验证网格和时间步敏感性，不能直接继承冒烟结果。

# fallback

网格失败不进入求解，场缺失不报告完成；缺正确的软件包时不借用其它软件的归档。

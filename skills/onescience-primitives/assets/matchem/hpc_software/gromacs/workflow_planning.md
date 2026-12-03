# description

以已有 TPR 规划 GROMACS 的运行、资源选择和结果检查。

# when_to_use

用户已有可用 TPR，需要执行 MD 或独立验证单进程/MPI 构建。

# inputs

目标 MD 阶段、TPR、匹配构建、分区与 DCU 数、预期产物和授权。

# outputs

指定阶段的运行日志、该算例启用的产物及本次作业状态。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确认 TPR 对应目标体系与阶段。
2. 按资源选构建，明确多个 TPR 中的目标。
3. 预检，经授权提交并跟踪。
4. 按 TPR 约定检查实际产物。

# constraints

单进程仅一个 DCU；MPI 路线也仅覆盖本卡运行器的单节点能力。

# next_phase_recommendation

生产任务按实际科学目标检查平衡、采样或其它质量要求。

# fallback

只有散装结构和拓扑时先安排 TPR 准备；MPI 环境不符时明确阻断，不静默改资源或计算输入。

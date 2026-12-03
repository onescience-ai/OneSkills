# description

按配体、受体和搜索区约定选择对接路径并解释其输出边界。

# when_to_use

需要为给定受体和配体生成候选构象，或验证已知单配体样例的 DCU 构建。

# inputs

受体、配体、搜索区、打分设置、预期产物和运行授权。

# outputs

候选构象 SDF、模型分数和本次运行日志。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确认目标仅为对接或最小运行验证。
2. 检查受体、配体和搜寻区域的一致性。
3. 预检并在授权后运行，核查构象及分数。

# constraints

源入口使用固定搜索区域和单配体；不将单算例外推为规模化筛选或实验结论。

# next_phase_recommendation

根据目标检查构象合理性、候选排序与独立验证，保留打分设置和输入版本。

# fallback

目标受体不适合固定盒时停止使用示例入口，为目标新建明确的搜索配置。

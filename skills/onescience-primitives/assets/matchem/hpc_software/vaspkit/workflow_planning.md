# description

用 VASPKIT 生成并检查可交给 VASP 的晶体预处理输入。

# when_to_use

已具备晶体结构，需要原胞或高对称 k 路径，而不是需要直接求得能带。

# inputs

晶体 `POSCAR`、对称性容差和经授权的赝势来源。

# outputs

原胞、k 路径、高对称点及其他本任务生成的 VASP 输入。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。

# procedure

1. 确定所需产物和晶体结构。
2. 选定容差，准备干净目录与赝势。
3. 执行任务 303 并检查本次输出。
4. 核对原胞与路径对应关系，再决定是否交给 VASP。

# constraints

当前只覆盖任务 303；共享 Slurm 入口的 DCU 申请不能解释为 GPU 执行。

# next_phase_recommendation

后续能带计算另写 VASP 输入、科学参数和验收标准。

# fallback

无对应资源则报告当前集群入口受限；无合规赝势不冒用其他数据。

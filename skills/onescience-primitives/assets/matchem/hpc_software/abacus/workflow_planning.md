# description

按科学基组要求选取 ABACUS 路线，并将电子自洽证据与集群状态分开。

# when_to_use

任务需要 PW 或 LCAO 电子结构求解，或需要独立验证两种基组路线。

# inputs

基组目标、结构、赝势、k 点、计算控制；LCAO 还要数值轨道。

# outputs

分路线的 `running_scf.log`、作业标识、SCF 状态和能量信息。

报告时区分预检、已提交和运行验收：预检可以记该步骤 `success`，但 `result_identity` 为 `not_a_result`；已提交而作业未终结时记 `partial` 并保留作业号。需要 `execution_result` 时，只登记已存在的绝对产物路径，在 `observation` 中记录已完成步骤、算例目录、缺失项、风险和下一步，以 `observation.validation_result` 记录本次 Slurm 状态与应用验收证据。 PW 和 LCAO 分别记录作业及验收结果，不以一条路线代替另一条。

# procedure

1. 按任务选择基组，不按可用队列选择科学方法。
2. 核对结构及 `PP_ORB` 引用，每条路线分开暂存。
3. 按目标分区预检，经授权运行。
4. 分支独立判断是否达到 SCF，并记录未覆盖项。

# constraints

源入口覆盖硅最小用例；每条路线使用一个 DCU，结果不能跨分支复用。

# next_phase_recommendation

正式比较应统一结构和方法、分别检查基组与采样收敛。

# fallback

缺 LCAO 资源只报告该路受阻；用户只要求 PW 时不准备无关轨道。

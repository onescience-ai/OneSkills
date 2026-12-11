# 训练试验的配置与结果

正式训练、续训和短试验均引用各自的训练量、预算和评测点。预留只能覆盖探针或达不到规定进度时，向编排器报告缺口，保留实际更新量、checkpoint 和停止原因。能否按原试验恢复依已采纳的续训语义和 Runtime 回执判断。

1. 准备阶段不更新模型参数。将已规划的 `baseline_config` 与 `overrides` 规范化为相同原生配置键，提供 `code_id`、`dataset_id`、`protocol_id`、`split_id`、`evaluator_id`、整数 `seed` 及 `start_id`（初始化或 checkpoint 身份）。用 `python scripts/trial_result.py <spec.json> <new-prepared.json>` 产出配置和指纹，供 Runtime 内部账本准入；源配置、入口、适配代码与数据版本可追溯，陌生开关不由训练执行方猜测。
2. 执行阶段把批准覆盖应用于已支持的原生训练入口，工作目录隔离，按冻结的训练时间/进度和评测点运行，提交仍经 Runtime 硬时限。原生入口在加载配置、构建模型与优化器后回报**实际生效配置**，不能直接复制预期值充当观测。若入口不能表达已批准配置或无法报告实际值，返回未执行/不具可比性，不擅改架构或优化器。
3. 原生 runner 输出带 `configuration`、`status=completed`、`hardware_id`、`clock_id`、可选 `peak_memory_bytes` 的原始 JSON，`points[]` 每项含 `training_seconds`、`optimizer_steps`、`seen_units`、`metrics` 和 `constraints`。同一 `clock_id` 下有效训练时间的计时边界必须一致；约束值为 `true`、`false` 或 `null`。`seen_units` 的样本/令牌等单位由评测协议冻结。同步后以 `python scripts/trial_result.py <prepared.json> <new-trial-result.json> --observed <raw.json>` 核对实际配置及指标。返回原始文件、验证后结果和日志 SHA256；不得用伪结果填补 OOM、超时、配置失效或不完整运行。作业实际耗时另取 Runtime 回执。
   正式候选将协议指定的最低进度传为 `minimum_progress`，其中可指定 `optimizer_steps`、`seen_units` 或 `training_seconds`。校验器据最后的实际观测判断是否达到最低进度。低于要求时保留原始观测，以未完成规定训练量交回编排器。

诊断依据、允许差异、固定项与判别预期沿用已采纳 `training_spec`。按处理因素核验 loss/mask/归约、采样、冻结/梯度路径、有效 batch 和更新数，不能只复制预期配置作为生效证据。当前 `trial_result.py` 核验配置与结果结构，不自动证明上述科研语义，所需检查和限制在日志/manifest 中留证。

代码、运行或环境依赖通过正式结果交回编排器派发，不由本技能自行调用。补依赖时保留原配置指纹、试验与作业绑定；现有回执满足要求就复用，不重复准备、预留或提交。

在消耗训练预算前核对已采纳协议要求的评测器入口、版本与最小验收记录是否就绪；缺失时提出具体依赖，不自行选替代指标。按实验检查范围在现有 manifest 中保留实际实例化结构、权重/初始化、训练方式、loss/mask、采样、冻结/梯度、优化器/调度、有效 batch/更新和停止原因。资源与作业实际证据引用 Runtime，不另建成本权威；完整实验验收由外部评测动作完成。

## 多轮身份与改法生效

保留父任务、round_id、原参照、允许差异和实际配置指纹；新科学trial与同trial恢复、技术重试分开。证明loss/mask/权重、真实采样、初始化、冻结/梯度、有效更新及选点策略与规格一致，不只记录配置被写入。成本引用同次Runtime，不建立余额。真实数据读取前登记适用访问manifest；用户禁止训练时只办理获准的非训练动作。

训练内验证服务选点，独立联合条件由Evaluation按协议验收。一条trial完成只返回当前事实，不自行追加下一轮，也不将科研指标未达标伪装成技术失败或演示。

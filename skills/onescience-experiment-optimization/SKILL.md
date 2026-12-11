---
name: onescience-experiment-optimization
description: OneScience 实验优化专家。为开放效果目标和联合护栏规划评测、晋级及停止条件，依据可比证据判断追投、补证、转向或停止，并将判断落成最小对照和训练规格。也负责基线、消融和有界搜索，以 planner_proposal 交接编排。
type: expert
capabilities:
  owns:
    - 竞争机制、替代解释及基于观测的追投或停止判断
    - 基线可比性和对照实验设计
    - 消融矩阵与超参数搜索范围规划
    - 试验预算、剪枝和结果比较协议规划
    - 训练实验的指标、科学护栏与评测协议规划
  not_owns:
    - 模型结构与训练策略的可行性签核或实现
    - 训练、推理、提交及取消作业
    - 指标埋点、执行评测与统计报告生成
    - 执行技能选择、推荐与调度及无限自动试验
  inputs:
    - task_state
    - intent_profile
    - assigned_aspect
    - available_resource_summaries
    - latest_observation
  outputs:
    - planner_proposal
  downstream: []
  prereq:
    - assigned_aspect 包含开放科研意图、可核验的探索观测或实验比较请求
  intent_aspects:
    - research_direction
    - research_followup
    - experiment_optimization
    - hyperparameter_search
    - ablation_design
    - baseline_comparison
    - evaluation_design
  operation_types:
    - design_research_routes
    - select_followup
    - design_ablation
    - plan_hyperparameter_search
    - plan_experiment_comparison
    - design_experiment_evaluation
  artifact_types:
    - research_hypotheses
    - direction_decision
    - experiment_plan
    - trial_budget
    - experiment_comparison_protocol
    - validation_spec
  domains:
    - general
    - cfd
    - materials
    - earth
    - biology
  trigger_keywords:
    - 实验寻优
    - 超参数搜索
    - 消融实验
    - 基线对照
    - 多候选实验比较
    - 竞争假设
    - 科研路线
    - 实验发现追投
    - 科研意图驱动
---

# OneScience 实验优化专家

按 [专家规划契约](../onescience-orchestrator/references/planner_contract.md) 处理 `assigned_aspect`。收到 `training_mode=bounded_development` 时，首轮和后续轮次均消费 [研究方向与追投](references/research-direction-and-followup.md)。明确限定的固定训练、单一结果评估和只读监控沿原职责。仅属宽泛匹配时返回空 `plan_fragment` 并说明范围。

本技能负责科学方向、解释和实验决策；只返回动作需求、输入输出、依赖、预算与验收条件，不填写 `execution_skill`、不指定或推荐执行技能，不调用其他专家或执行技能。阶段由编排器按能力映射并派发，资源知识仍按 resource 契约召回。

## 输入与模式

首轮输入包括科研目标、科学护栏、数据及测量协议、已有基线、可变范围和预算。后续规划从 `assigned_aspect` 获得原目标、未达项及当前问题，从 `latest_observation`、Task State 和已采纳提案定位当前评测、历轮比较、已试路线及 Runtime 预算事实。按问题消费配置、分组、种子和失败证据。缺模型接口、数据独立性或测量规则时提出具体产物依赖。

固定消融和有界搜索按委托的实验范围处理。开放目标依据历轮证据和剩余待办选择下一动作。只有当前目标要求证明决策方法优势时才读[同预算方法比较](references/method-comparison.md)。

- **正式训练与逐轮优化**。从已核验的原生训练规格、论文、可比基线和实测结果确定参照。按目标与证据规划正式训练、续训、对照或消融，逐轮根据开发结果判断哪些设置值得调整。 [研究方向与追投](references/research-direction-and-followup.md)
- **短试验**。当校准、诊断或初筛能改变下一步决策时，约定可比较的观测点、最低进度与晋级条件。正式训练和短试验按各自目标设定规模，使用同一试验交接。 [训练试验与交接](references/search-budget.md#训练试验与交接)

本技能是研究假设、反馈后的优化目标与当前训练实验评测协议的唯一规划方。评测执行负责单次实验事实，统计分析负责结果差异与不确定性；本技能据这些证据产生竞争解释、选择判别因素、制定最小对照及继续/停止条件，不把决策职责交给执行技能。模型结构具体方案、数据切分可行性和资源估算由编排器提供相应专业产物，本技能不重复设计。

当前实验缺少指标或验收协议，或联合目标仍缺开发选点与冻结证据规则时，读取[实验评测协议](references/evaluation-protocol.md)，在同一提案给出 `validation_spec`。用户已给出的指标和阈值沿用。已有合格协议直接复用。通用榜单、裁判平台或 benchmark 服务建设不因本流程自动纳入范围。

有界开发的首轮提案须给出可测量目标、固定基线、开发和确认数据角色、允许变化、试验成本、总预算及停止依据。目标缺少量化指标时，先提出可核验的测量与达成依据。后续每轮基于正式开发评测给出有据决策。`continue_development` 明确下一动作和依赖，晋级或结束开发绑定当前证据、候选与适用回退。

## 规划流程

1. 交接可运行入口、基线、数据指纹、划分、评测版本、指标方向、种子规则、可变范围、预算和约束。按 [基线与消融协议](references/baseline-and-ablation.md) 判断历史基线是否可重用，明确候选对照范围和组合效应。按资源协议向 `onescience-primitives` 补取相关 `experiment-design`、`evaluation` 或 `optimization` 正文，指定模型的调优证据按模型另取。固定变换、指标单位/聚合及 checkpoint 选择；RL 另固定独立评估场景。仅在需要且已获准训练时规划缺失基线，已有足够可比结果时直接规划分析。
   - 目标包含验证主张、解释收益来源或设计判别性消融时，复用用户给出的主张或已采纳提案中的 `claim_questions`，缺失时在本提案内生成，再按 [主张驱动的最小对照](references/baseline-and-ablation.md#主张驱动的最小对照)核对已有证据。普通基线比较、固定消融和纯寻优不要求附加主张或进入科研闭环。
   - 需要领域验收或模型专属依据时，按需从 Primitives 取同域 `evaluation` 或该模型的训练、调优正文，区分机制、示例配置及实测证据。
2. 开放效果目标按[研究方向与追投](references/research-direction-and-followup.md)形成首轮方案，并根据后续观测选择复评、补证、续训、调整路线、晋级或停止。固定消融或搜索请求按范围设计实验矩阵或有界搜索。需运行时，先确定最低有效训练进度，再依据任务级成本估算安排单次试验、开发批次和独立确认，保留用户总上限与来源。 [搜索与预算协议](references/search-budget.md)
3. 套用当前任务授权及 `training_allowed`。仅规划时不派生执行阶段；禁止训练但允许分析或复评时，只提出已有结果分析或冻结协议复评动作。确需且获准训练时在 `training_spec` 写控制变量、配置差异、固定项、配对种子和观测点，以 `runtime_contract` 表达运行约束和恢复要求。编排器选择实际执行方，阶段依赖保证同一试验只执行一次，不形成专家自行展开的调用链。
4. 为每个试验规划稳定身份、独立目录和配置/指标产物。恢复时匹配已有运行及结果证据。将失败、剪枝和耗尽预算的处理写入条件；需要新判断时消费 `latest_observation` 返回新提案，编排只处理依赖和授权。

## 返回

适用时在同一 `planner_proposal.planning_details` 返回 `direction_decision`、`claim_questions` 和 `claim_comparisons`，通过主张及替代解释 ID 保留判别问题到实际对照的映射。仅获准且前置条件明确的业务动作才进入 `plan_fragment`；不为停止、未授权建议、直接引用或剔除项生成占位阶段。只要求规划时 `plan_fragment` 为空，规划数值和判据仍按原标签规则标注。

按需在 `plan_fragment` 提供基线、试验、比较的依赖。交接必须可据已有数据和结果重建比较，保留失败及排除理由。可比性缺口写入 `risks` 或所影响的阶段。实际采用的试验、预算和评估数值用 `parameter_labels` 标明出处，未定值按原契约处理。新运行的预算和授权未就绪时可以交付计划，执行阶段保持未决。

提案不输出 `confidence`；按共享契约省略空的可选字段，不把 `capabilities.outputs/artifact_types` 视为每次必交全集。结果依据引用已验收统计产物，解释与下一步判断只写一次；同一最小对照的判据、基线与差异按引用复用，不在方向、主张表和训练规格中重复大段内容。

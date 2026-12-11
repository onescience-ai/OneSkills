---
name: onescience-experiment-analyzer
description: OneScience 实验分析执行技能。消费实验评测结果做跨运行统计、误差模式、可视化和分析说明。不负责单次实验评分、研究假设或优化决策。
type: executor
capabilities:
  owns:
    - 实验评测结果的跨运行统计与误差模式分析
    - 固定预算短试验比较
    - 训练曲线与实验结果可视化
    - 实验分析说明与不确定性报告
  not_owns:
    - 原始数据分布缺失异常及组间差异分析
    - 单次实验评分与规格符合性验收
    - 研究假设及竞争机制生成
    - 优化目标与追投决策
    - 任务规划与后续技能调度
    - 代码生成、训练与推理
    - 综合报告、科研证据编译与已审终稿
    - 科研主张的独立语义审查
  inputs:
    - step_handoff
    - experiment_evaluations
    - analysis_config
    - validation_spec
    - run_evidence
  outputs:
    - analysis_report
    - visualization
    - charts
    - short_trial_comparison
    - diagnostic_evidence.json
    - execution_result
  downstream: []
  prereq:
    - 当前获准分析的已有实验评测产物就绪
  intent_aspects:
    - experiment_analysis
    - visualization
  operation_types:
    - compare_experiment_results
    - compare_short_trials
    - analyze_training_diagnostics
  artifact_types:
    - analysis_report
    - visualization
    - short_trial_comparison
    - diagnostic_evidence
  domains:
    - earth
    - biology
    - materials
    - cfd
    - general
  trigger_keywords:
    - 实验结果分析
    - 跨运行统计
    - 跨实验比较
    - 短试验比较
    - 误差模式
    - 训练诊断
---

# onescience-experiment-analyzer

## 输入与职责

默认消费调用方的 `step_handoff`；文件模式沿本次请求与回执路径。分析主结果和诊断保存至 `artifact_layout.analysis` 或本步骤明确绑定的目录。遵守[文件交接契约](../onescience-orchestrator/references/file_handoff_contract.md)和[执行交接契约](../onescience-orchestrator/references/execution_handoff_contract.md)，继承当前授权与禁止训练等约束。

消费 Experiment Evaluation 的逐样本评分、实验评测和运行证据，输出跨实验差异、误差条件、效应、不确定性及图表。原始数据分布、缺失、异常和组间差异分析归 Data Analyzer；研究假设、竞争解释及下一轮优化目标归 Experiment Optimization；数据处理和结构方案不在本技能设计。

只执行编排器下发的当前动作。可在 `execution_result.observation.next_recommendation` 提出所需后续分析、复评或专业判断及建议承接技能，分析结果和依赖统一交回编排器，不自行展开评测、规划或训练链。分析说明解释本次统计方法、结果和限制；跨材料组织的综合报告、证据编译与已审终稿由 Report Generator 承接。

## 分析流程

多次模型运行或独立科学评测按[运行结果比较](references/result-comparison.md)核对可比性和指标来源，使用真实产物比较。训练分析按需召回专业验证契约，保留运行/数据指纹、单位、mask、有效分母和分布式去重；科学阈值、测试集及对照范围沿用方案，不自行触发重训。

主张对照使用 `step_handoff.inputs.validation_spec` 和 `task_context.relevant_artifacts`，按证据引用与每条 `(comparison_id, claim_id)` 的独立判据报告统计证据，不重新选基准、改阈值或复评模型。无法核验的证据单列为缺口，不能当作反证；不代替 Research Review 的独立主张验收。

按冻结切片对逐样本结果做统计汇总属于本技能；按预测/标签重新评分属于 Experiment Evaluation。输入只有预测/标签或指标口径不齐时，返回评分依赖，由编排器安排；已有指标实现可共享，不另设评分权威。

- 跨运行统计与短试验比较：读取[运行结果比较](references/result-comparison.md)。从已交接的当前及历史产物选择适用参照，按同路线的可比观测分析变化、转折及不确定性。短试验使用本技能的 `scripts/compare_short_trials.py`，保留实际观测、配置差异和失败分母。
- 做误差诊断、为未完成目标补证或为协议声明的冻结前复核提供分析时，读取[诊断分析](references/diagnostic-analysis.md)，沿用 `inputs.operation_type=analyze_training_diagnostics`。根据协议报告效应、总体与切片权衡、独立单位覆盖和不确定性，绑定当前评测和数据角色。机制解释、改法和追投决定交专业规划。
- 实验结果可视化：使用当前比较中已核验的评分、曲线和分组数据生成图表，标明运行身份、比较轴、单位、聚合、缺失/失败及不确定性。可按需复用[领域可视化规范](../onescience-data-analyzer/references/visualization.md)中的图表规范与领域资产；结构三维渲染仍由 Data Analyzer 承接。出图不重新评分或替换冻结比较协议。

## 交付

默认交当前分析主结果和 `execution_result`，包含简短方法、来源与限制。图表和独立诊断文件按当前要求生成；已有分析产物足够时引用，不另编内容相同的报告或诊断包。`analysis_report` 是本次分析记录，不承接综合报告或最终报表编制。

`capabilities.outputs` 是可用产物全集，不要求每次全部输出。`short_trial_comparison` 与独立诊断的字段及真实来源要求见对应流程；缺失输入或不可比部分按实际范围返回 `partial` / 阻断，科学无增益和技术失败分开报告。

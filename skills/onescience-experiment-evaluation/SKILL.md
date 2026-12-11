---
name: onescience-experiment-evaluation
description: OneScience 训练实验评测执行技能。按既定实验规格核对单次实验的实际模型结构、训练方式和策略符合性，评测效果、科学约束、资源成本、效率及稳定性，输出带证据的实验评测；不设计协议、不做跨实验统计、不决定优化目标。
type: executor
capabilities:
  owns:
    - 单次训练实验规格符合性评测
    - 实际模型结构与训练策略证据核对
    - 冻结协议下的开发复评与独立确认评分
    - 单次实验效果科学约束及效率稳定性评测
    - 逐样本评分与失败分母记录
  not_owns:
    - 评测协议与指标选择
    - 跨实验统计及误差模式分析
    - 优化目标与研究假设制定
    - 模型结构设计
    - 训练及训练内验证
    - 无隔离执行生成代码
    - 后续技能调度
  inputs:
    - step_handoff
    - experiment_spec
    - validation_spec
    - trainer_run_manifest
    - run_evidence
    - model_identity
    - frozen_samples
    - predictions
  outputs:
    - execution_result
    - experiment_evaluation.json
    - sample_results.json
  downstream:
    - onescience-infer
    - onescience-runtime
  prereq:
    - 当前动作所需的既定实验或评测协议
    - 可读取获准的实际实验产物或评分输入
  intent_aspects:
    - experiment_evaluation
    - independent_model_evaluation
  operation_types:
    - evaluate_training_experiment
    - inspect_experiment_compliance
    - run_benchmark
    - score_fixed_predictions
  artifact_types:
    - experiment_evaluation
    - sample_scores
  domains:
    - general
    - biology
    - earth
    - materials
    - cfd
  trigger_keywords:
    - 训练实验评测
    - 实验符合性
    - 训练策略评测
    - 独立基准评测
    - 逐样本评分
    - 固定 benchmark
---

# onescience-experiment-evaluation

## 输入与职责

按[执行契约](../onescience-orchestrator/references/execution_handoff_contract.md)消费当前 `step_handoff`，评测一份实验规格下的单次运行；多运行任务分别输出记录，不在本技能计算跨种子/跨方案效应。Experiment Optimization 决定研究目标、协议、对照和下一轮改法；Model Design 设计结构；本技能只按已有规格检查实际执行和结果。Experiment Analyzer 消费本技能产物做分布、切片差异及跨实验统计；综合报告由 Report Generator 编制。

- **完整实验评测**需要已采纳的 `experiment_spec`（或上游 `training_spec`、结构规格的明确引用）、`validation_spec`、Trainer manifest、Runtime 回执和相关实际产物。
- **固定预测评分**只要求模型身份、冻结样本及标签、协议、评测器和预测。

继承当前范围，未纳入范围的维度可省略。

需要推理、受管运行或新专业决策时返回依赖与建议，由编排器派发。评测沿用既定指标、阈值和执行范围。

## 评测流程

1. **绑定评测对象。**核对实验与运行、规格、模型与 checkpoint、数据角色和评测器身份，检查原始产物与指纹。引用已有训练、作业和预算记录。
2. **核对评测器与实际执行证据。**检查已选定的领域或模型专属指标，以及评测器的入口、固定版本、输入输出、单位、mask、聚合、失败分母和验收用例。优先复用模型原生评测实现，指标沿用既定协议。按当前范围核对下表各维度，依据 Trainer 自检记录及实际生效证据验收。缺评测实现或确需复测时，提出相应依赖，评测步骤内禁止重复训练。
3. **复用合格预测。**缺预测、运行条件或实现支持时，返回输入、所需产物和恢复位置，可建议 Infer、Runtime 或 Coder，由编排器派发。缺科学判据时，报告专业规划缺口并沿用既有标准。
4. **按协议评分。**保留预定义分组评分及失败分母。配对分析、核验或协议需要逐样本结果时，按[实验记录](references/experiment-record.md#联合验收与续接证据)提供或引用可对齐的记录。开发评分和回退后的确认评分分别绑定实际被评分的模型。补充知识通过 Primitives 获取，评分沿用既定判据和已核验的评测器。
5. **交付单次实验评测。**跨运行差异、误差模式与不确定性由 Experiment Analyzer 分析，竞争解释和优化目标由专业规划决定。确认集按冻结切片和既定规则使用。

### 评测维度

| 维度 | 依据与输出 |
|---|---|
| 完成情况 | 真实停止原因、有效更新、checkpoint、日志与产物完整性；训练失败单列，不赋零分当科学负结果 |
| 结构符合性 | 实例化模型/运行清单的组件、层/维度、参数规模、初始化和权重身份与结构规格是否一致；缺实际证据为未知，不据模型名字确认 |
| 训练方式及策略 | 按从头训练、微调、续训、蒸馏或课程等既定方式核对实际 loss/mask、采样、冻结/梯度更新、优化器/调度、有效 batch 和恢复状态；不判断哪种策略下一轮更值得试 |
| 效果与科学约束 | 按冻结数据、单位、聚合和分母计算指定指标，逐项核对护栏；不从一个总分推演未测物理/生物性质 |
| 资源、成本与效率 | 引用同次 Runtime/账本的设备类型和数量、申请/实际时长、可观测峰值显存/内存、失败耗用及实际计费；结合 Trainer 有效更新/样本数按协议计算吞吐、单位成本或达标成本。不从 GPU 型号猜功耗、碳排或费用，不把申请资源当实际使用；缺测量标未知，不另算余额 |
| 稳定性与可复现条件 | 核对 OOM/NaN/中断、恢复及数值异常、配置与代码/数据/环境/种子/checkpoint 身份和日志可追溯性；跨种子统计交给分析，记录齐全不等于已独立复现 |

### 开发复评与独立确认

仅当当前步骤绑定开发复评或独立确认协议时核对对应数据角色。开发复评提供探索证据，最终确认核对冻结候选、参照和独立数据。联合判据在协议绑定的同一候选、参照和数据角色上共同验收，训练内最佳指标仅作过程证据。确认失败时回传实际违反项与数据访问限制，由编排器处理父任务和后续专业依赖。

## 固定预测评分工具

评分能力由 `validation_spec` 与相应已验证的评测器确定。内置的 `scripts/score_predictions.py` 是本地标量任务的备用工具，支持 `accuracy`、`mae` 和 `rmse`。

- 请求 JSON 包含 `protocol_id`、`model_id`、`metric`、`split_sha256` 和 `predictions_sha256`。
- 真值 CSV 包含 `sample_id`、`target` 及可选的 `group` 列，预测 CSV 包含 `sample_id` 和 `prediction`。
- 空白或缺失预测计入失败分母。重复样本和冻结样本集之外的预测会被拒绝。

在技能目录运行以下命令，输出目录应为新目录。

```bash
python scripts/score_predictions.py request.json samples.csv predictions.csv new-output-dir
```

默认生成 `scope=fixed_predictions` 的 `experiment_evaluation.json`。需要导出逐样本表时加 `--sample-results`，主结果会记录该表的路径和 SHA-256。仅成功样本的指标须与实际评分覆盖和失败分母一同解读。

复杂科学指标、检索、检测和分割使用已核验的对应 runner，适配器以实际可用性为准。语言模型模板、容器和评分隔离另行核验。上游 harness 默认不注册，禁止在本地执行待测生成代码。

## 交付

默认交付 `experiment_evaluation.json` 和 `execution_result`。完整实验评测引用实际运行与既定规格，记录检查结果、指标及失败分母、资源成本和限制。固定预测评分使用 `scope=fixed_predictions`，范围限于评分。字段和证据来源见[实验记录](references/experiment-record.md)。

正式评测记录按 `artifact_layout.evaluation` 下的步骤尝试定位。原生指标、逐样本评分及任务交付明细使用 `artifact_layout.evaluation_outputs` 或任务指定目录，由正式记录引用。文件模式沿本次交接路径写回正式回执。

评分汇总写入主结果，无须另建 `evaluation_manifest.json`。原生评测器已有合格汇总或逐样本产物时直接引用，保留来源与口径。诊断、统计、核验或协议要求逐样本表时交付或引用该表，并报告必需数据的缺项。`capabilities.outputs` 列出按需使用的产物。

### 状态与续接

- `success` 表示当前评测动作完成。规格是否满足以 `checks[].state` 为准，候选晋级和科研主张另由对应流程判断。
- 样本失败或必需维度缺证据，导致当前评测不完整时返回 `partial`。必需授权、输入或能力确实无法取得时按契约阻断。
- 联合要求须在同一候选、固定参照和数据角色上验收。保留实际违反项，确认失败时将事实和数据访问限制交回编排器。父任务状态由编排器处理，补证或训练由专业规划决定。依赖补齐后只续接缺失评测，复用合格预测。 [联合验收与续接证据](references/experiment-record.md#联合验收与续接证据)

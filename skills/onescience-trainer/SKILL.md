---
name: onescience-trainer
description: OneScience 科学模型训练执行技能。用于用户希望基于文本说明、网页说明、本地项目路径、已有 checkpoint 或项目原生训练入口来复用、适配或生成并执行模型训练工作流，覆盖气象/地球系统、生信、材料、流体和通用科研模型等领域，包括训练信息获取、既定数据契约落实、训练策略整理、完整训练脚本内容生成、训练执行组织以及结果验证。接收格式与 onescience-orchestrator 调用执行技能时的 step_handoff 保持一致，返回 execution_result。需要时协调交接给 onescience-coder、onescience-runtime 以及数据工作流技能。
type: executor
capabilities:
  owns:
    - 训练信息获取
    - 既定数据契约落实
    - 训练策略整理
    - 训练脚本内容生成
    - 训练执行组织
    - 训练过程自检与训练产物完整性验证
  not_owns:
    - 代码落盘
    - SLURM提交
    - 环境安装
    - 专家及执行技能的正式调度
  inputs:
    - step_handoff
    - training_contract
    - resource_requirements
    - training_config
    - checkpoint
    - data_path
  outputs:
    - training_script
    - training_result
    - checkpoint
    - validation_result
  downstream:
    - onescience-coder
    - onescience-runtime
  prereq:
    - 训练目标已明确
    - 数据路径已知
  intent_aspects:
    - model_training
    - training_execution
  operation_types:
    - create
    - run
    - prepare_experiment_trial
    - execute_experiment_trial
  artifact_types:
    - code
    - model
    - log
    - trial_configuration
    - trial_result
  domains:
    - earth
    - biology
    - materials
    - cfd
    - general
  trigger_keywords:
    - 训练
    - train
    - 微调
    - finetune
    - checkpoint
    - 训练脚本
---

## 输入获取方式

本技能支持两种输入方式：

1. **上下文 handoff**（默认）：从调用方传入的 `step_handoff` 获取任务信息。
2. **文件 handoff**（autonomous_mode）：读取调用方绑定的本次交接文件，完成后原子写回对应回执。

已有任务沿已绑定的交接路径恢复。未指定文件交接时使用上下文 handoff。

文件交接格式参见 `skills/onescience-orchestrator/references/file_handoff_contract.md`。

# OneScience Trainer

## 职责

将本技能作为科学模型训练任务的执行工作流。把 orchestrator 交给本技能的当前步骤，例如“根据网页说明生成训练脚本”“基于已有 checkpoint 继续训练”“按文本给定的数据与优化器约束生成微调入口”“整理训练计划并提交训练”，转化为从训练信息获取到结果验证的可追踪闭环。

本技能只消费当前训练步骤，不重新规划完整目标。负责在已采纳专业方案内落实数据、split、loss、optimizer、scheduler、评测/checkpoint、日志和验证要求，保存在 `trainer_workdir`。需要代码落盘、运行或环境产物时，记录依赖并可建议 Coder / Runtime；由编排器正式派发并续接 Trainer。训练语义由 Trainer 持有，调度权不随当前步骤转移。

## 工作流

训练内验证只服务于过程监测、早停及检查点选择；结束时交付实际配置、更新和产物证据，不代替外部单次实验评测或跨实验统计。后续评测消费这些已有事实，不要求 Trainer 为验收重训或另建运行记录。

接收 `inputs.training_contract`、数据/权重清单和专家方案，沿用既定切分、结构、预算及比较协议。试验数量、最低有效训练量和预算从已采纳的实验优化与算力方案取得。Trainer 不自行制定轮数、总额、墙钟或缩短正式训练。缺项或预算与最低有效进度冲突时，带具体缺口交回编排器。先继承会话和 handoff 的执行范围、已有连续执行授权、输出目录及禁止事项。用户禁止训练或
`execution_flags.training_allowed=false` 时，只完成所需计划/代码和获准检查，阶段 5 不执行
训练、参数更新、训练 dry-run 或作业提交，阶段 6 只验证实际交付，不生成训练指标。
论文任务以原始用户要求和上游唯一 `reproduction_spec.md` 为科学依据；通用训练建议不能覆盖
该规格或填补其未决项。缺口按目标实验/阶段交回编排器，可建议 paper-repro 从官方 GitHub 只读补证后更新
同一规格；仍缺失则保留，继续独立可交付部分，不把 `ASSUMPTION` 当作论文设定。

工作路径按[任务约束与产物目录](../onescience-orchestrator/references/task_output_layout.md)解析。`trainer_workdir` 保存本次训练计划、manifest、运行引用和验证记录，默认使用 `artifact_layout.training/<run_id>/`。采用任务指定的代码、数据和权重路径，未指定时分别使用布局中的对应角色。生成代码和执行训练前，读取工作目录中已落盘的知识文件。

`direct_reuse` 保留原生入口，跳过新增训练代码；适配或新实现时明确配置、数据适配、loss、评估及测试要求，将落盘依赖交编排器，可建议 Coder，不让实现方重新决定训练语义。

在消费上游交接或生成产物前，先读取 `references/workflow_contract.md`。根据 `step_handoff.step_goal`、`task_context.user_goal`、`inputs`、`resource_bindings` 和用户直接请求，按资源协议调用 `onescience-primitives`：指定模型时请求对应版本和模式的训练正文，按需补领域和通用的 `task-data`、`training-strategy`、`training-experience`、`evaluation`，另取所需模型、数据和框架接口。外部分词、分布式预训练、文本后训练或长上下文确为目标时另查 `research-model-training-tool-selection`，涉及 TRL 时取版本化检查。不得跳过初始召回；只消费用户提供、上游已展开或 `matched_resources[*].content` 中的依据。通用规则与推理接口不填补缺失的单模型训练证据。

资源召回是 trainer 内部子流程，`resource_retrieval_request` 不是面向用户或上游的最终执行结果。先运行已安装 `onescience-orchestrator/scripts/discover_skill_metadata.py`（默认扫描其兄弟技能，独立调用时从当前技能目录定位 `../onescience-orchestrator/scripts/`；多根目录用 `--skills-root` 指定，不调用原生元信息接口），根据完整的 frontmatter 元信息选择匹配的 `type=resource` 技能；优先原生调用，不可用时只临时挂载已选 resource 技能正文，取得 `resource_retrieval_result` 后卸载并继续阶段 0 到阶段 3。两种上下文能力都不可用时才返回明确缺失；不得只输出请求 YAML 后结束当前训练步骤。

阶段 0 到阶段 3 在执行前评估资源是否足够；缺失或粒度不符时按阶段目标补召 resource 并完成产物。阶段 4 据此确定入口复用或适配；需改代码时生成训练内容与落盘依赖，交回编排器派发，不直接调用执行技能。

获准执行时，按训练交接声明入口实际读取的数据集、模型包、初始权重或续训 checkpoint。以资源需求传递 README 中已确认的仓库 ID、下载目录名、下载文件名和必需的相对路径。使用目标环境经过校验的实际路径更新运行配置。只做计划或代码时将实际获取视为待执行事项。 [训练交接](../onescience-orchestrator/references/model_training_handoff.md)

随后按顺序执行以下阶段，并在进入某个阶段时读取对应阶段文件：

1. 输入获取：读取 `references/phase_0_input_acquisition.md`
2. 训练知识整理：读取 `references/phase_1_training_knowledge.md`
3. 数据与切分规划：读取 `references/phase_2_data_and_split.md`
4. 训练策略规划：读取 `references/phase_3_training_strategy.md`
5. 入口复用或训练代码生成：读取 `references/phase_4_codegen.md`
6. 训练执行：读取 `references/phase_5_execution.md`
7. 结果验证：读取 `references/phase_6_validation.md`

### 试验训练

- 多轮训练沿用 handoff 给出的原任务、轮次、已采纳训练规格、固定参照和允许差异，完成并回传当前训练步骤。后续科研判断和调度交回编排器。
- 正式候选训练、续训和短试验均按已采纳规格执行。纳入账本的试验在准备阶段生成配置指纹，执行阶段绑定准入回执并核对实际配置和训练量。后续重试和晋级由编排器按各专业回执办理。 [训练试验契约](references/short_trial.md)
- 诊断驱动改造沿用 `training_spec` 中的证据引用、基线、允许变化、固定项、配对种子、观测点、科学护栏和预算。缺关键原生配置或实现支持时交回相应依赖。按照[改法生效检查](references/phase_6_validation.md#诊断驱动改造)核对本次改动的实际证据。

## 交接边界

### 输入契约

本技能接收的调用信息必须与 `onescience-orchestrator` 调用 executor 的格式一致：

```yaml
step_handoff:
  step_id: <步骤ID>
  execution_skill: onescience-trainer
  step_goal: <本步骤目标>
  task_context:
    user_goal: <用户最终目标>
    constraints: <约束列表>
    relevant_artifacts: <相关产物>
  resource_bindings:
    - path: <资源标识或路径>
      type: <资源类型>
      purpose: <用途>
  inputs: <训练所需输入，例如说明文本、URL、模型、checkpoint、数据、参数、运行方式>
  required_outputs: <要求输出>
  completion_criteria: <完成标准>
```

如果用户直接调用本技能而没有显式 `step_handoff`，先把用户请求规范化为等价的 `step_handoff`，再进入工作流。

### 输出契约

返回结果必须与上游交接格式一致，使用 `execution_result`：

```yaml
execution_result:
  skill: onescience-trainer
  status: <success | partial | failed | blocked>
  artifacts:
    <产物清单>
  observation:
    summary: <执行摘要>
    completed: <已完成内容>
    missing: <缺失项>
    risks: <风险>
    next_recommendation: <下一步建议>
```

### 依赖建议与恢复

按[统一交接](../onescience-orchestrator/references/execution_handoff_contract.md#step-owner依赖建议与统一调度)在正式结果中返回缺项、所需产物、理由、验收标准和恢复位置；可建议承接者，不直接调用：

- 代码落盘可建议 Coder，传已定义内容及路径/散列；不将未决训练决策留给实现方。
- 运行可建议 Runtime，准备 `runtime_request.json`，包含入口、环境/package、预算与原试验身份；环境和站点依赖由编排器进一步组织，不由 Trainer 展开链路。
- 实质数据准备列输入、转换/验证动作和目标数据契约，可建议对应数据执行能力；不静默重划分。

保存 manifest、当前阶段和原步骤/尝试、准入及作业引用后返回。编排器补依赖后以正式回执续接，已有代码/运行不重做，原作业在途只观察，补依赖不构成重试或新的预留。真正重训/重试须沿用专业方案、预算和授权；需改科研方案时回编排组织专家判断。

当用户只要求规划或代码生成时，不要静默安装 package、提交远程作业或下载大型数据集。如果用户明确要求运行训练，则在完成必要的预检和授权后继续进入执行阶段。

Trainer 只拥有当前训练语义及验收，不拥有全局工作流；所有专家与执行技能派发归编排器，资源知识召回沿用原协议。

## 证据规则

优先使用一手训练来源：用户提供的文本、URL 页面、项目 README、训练文档、配置文件、checkpoint 元数据、训练脚本说明和用户提供的文件。使用在线页面、package 元数据、公共数据目录或当前 API 时，必须确认最新信息，并在最终报告中引用来源。

不要编造缺失的模型路径、训练入口、checkpoint 路径、optimizer、scheduler、batch 语义、数据 schema、split、归一化、变量、单位、采样率、分布式策略、日志路径或指标名称。无法确认的项在 `source_capture.md`、`training_knowledge.md`、`training_plan.md` 和运行 manifest 中标记为 `MISSING:` 或 `ASSUMPTION:`。

领域特有元数据只在对应任务中作为附加规则处理：

- 气象/地球系统：保留时间范围、历史窗口、lead time、变量、level、网格、投影、单位和归一化来源。
- 生信：保留物种/参考版本、序列或特征命名、坐标约定、样本/批次元数据和预处理来源。
- 材料：保留结构/组成、晶胞、势函数或描述符、单位、边界条件和结构约束。
- 流体/CFD：保留网格/mesh、边界条件、时间步、物理量单位、无量纲参数和守恒量检查来源。
- 通用科研模型：保留输入 schema、单位、坐标/索引、预处理和输出解释。

## 必需输出

至少在 `trainer_workdir` 中生成或更新以下产物：

- `training_request.json`：从 `step_handoff` 派生出的训练请求和约束
- `source_capture.md`：文本或 URL 中已确认的训练事实、来源与缺口
- `training_knowledge.md`：有来源的训练事实和缺口
- `data_preparation_plan.md`：数据与切分规划
- `data_manifest.json`：训练数据清单、schema 和来源记录
- `training_plan.md`：训练策略、依赖、脚本契约和验证标准
- `trainer_run_manifest.json`：覆盖所有阶段的结构化状态
- `coder_task_description.md`：当需要代码落盘时，交给 `onescience-coder` 的自包含落盘任务描述
- 如果需要代码，则给出生成代码、项目原生入口或命令引用，并在 manifest 中标注其位于 `code_save_dir` 或项目原生路径
- 如果执行过训练，则给出执行日志或 runtime 结果引用
- `validation_report.md`：脚本、日志、checkpoint、指标和剩余风险

最终回复和结构化返回必须报告状态、`code_save_dir`、`trainer_workdir`、关键产物、执行状态、验证状态和未解决阻塞项，并以 `execution_result` 作为返回交接物。

## 显式训练监控要求

按监控任务卡生成 OneScience 优先、原生 TensorBoard 兜底的接入；保持原训练与采集流程。正常训练不附加 verify 或监控验收阶段，诊断仅在明确需要时进行。代码交付不授权安装或运行。

## 持久化训练监控要求

本节仅适用于 OneCode 中用户明确要求监控，或已有训练任务配置要求监控的训练。普通代码生成、未要求监控的训练和其他宿主继续使用各自原有流程，无需为本节额外登记 OneCode 平台任务。

在上述场景中，通过原有提交工具为本次执行携带 onecode_execution={task_type:"training",monitoring:{enabled:true}}，不提前登记训练脚本。MCP 同时在 monitoring.work_dir 提供本次实际绝对工作目录，沿用真实提交连接和区域；SSH/本地复用实际执行连接及其允许目录。生成代码使用注入的 ONECODE_TENSORBOARD_DIR 写本次事件，平台直接绑定该目录，默认采集不要求生成或等待 runtime.json；仅自定义目录发现或 SCNet 实际子作业身份交接复用标准报告辅助，不自行拼装 JSON。不把项目默认目录当作采集授权范围。只生成代码时交付这些接入逻辑与说明，不登记运行、不提交作业。跨会话执行依据当前请求或明确继承的 handoff 判断监控需求，不扫描脚本或创建入口清单。

## 训练监控知识

通过 resource 取得 pytorch-training-monitoring-integration、onescience-training-monitoring 和 native-tensorboard-monitoring 的真实正文；OneCode 另取 onecode-training-monitoring。任务卡统一维护正常流程和后端策略，各工具卡提供接口与示例。正常生成、提交和训练不额外执行 verify，也不要求召回监控验收契约；仅用户明确要求验证或诊断时读取 training-monitoring-verification。

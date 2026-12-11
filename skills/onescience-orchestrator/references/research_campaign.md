# 科研实验闭环的编排交接

有界开发使用[决策续接契约](intent_followup.md#有界开发的冻结前检查)登记首轮规格、复核当前试验、提交冻结与更新父任务状态。任务运行脚本执行已派发的动作。编排器根据每批回执重新选择下一步。

获准执行的模型训练默认进入有界开发。首轮试验前由 Experiment Optimization 确定目标、基线、开发评测、可调整范围、最低有效训练量和停止条件。Compute Planner 按实际入口与目标环境估算单试验成本、批次成本和确认预留。编排器采纳有依据且在授权范围内的执行预算，保留用户实际声明的上限和来源。每批开发评测后，将评测、适用诊断和 Runtime 耗用证据交 Experiment Optimization 决定补测、调整、继续、晋级或停止。明确固定的训练、实验矩阵和既定复现协议沿用户范围执行。

适用于开放科研意图、按实验信号追投并独立确认的训练任务。普通单次训练、固定消融和纯寻优不因本流程自动进入两轮；只要求分析或审查时只执行对应动作。研究目标、竞争解释、对照与当前实验评测协议由 Experiment Optimization 在同一提案规划；`evaluation_design` 兼容方面也归该专家，不存在独立评测设计技能。Model Design 依据编排器交接的当前设计意图设计结构：输入由原始用户科研目标、已验收反馈结论及其来源/不确定性、当前模型和约束组织；初始设计与反馈再设计沿同一职责，不以先取得实验优化提案为前提。仅调整训练策略无需召回结构设计。数据及算力方面按需召回。知识沿资源协议请求，不在编排器硬编码领域判断。

所有 expert / executor 的正式派发由编排器完成。专家只给动作、依赖、产物及专业判据，不填写或推荐承接技能；编排器按完整能力视图映射实际 owner。执行技能可报告依赖与建议承接者，但必须返回正式结果，不能自行展开训练、推理、复评或审查链。科学方案冲突与新判断回专家，不由编排器按分数或置信度代替决定。

1. 将专家通过 `planner_proposal` 提供的依赖和完成标准融合到同一计划。在 Task State 的 `research_campaign.trial_step_ids` 记录计划中 `execute_experiment_trial` 对应的 Trainer `step_id`，在发出准入请求前持久化；普通训练步骤不加入，即使它与试验共享 `task_id`。Task State 只保留计划身份、批准的 `budget`、`protocol`、阶段冻结及证据绑定，不维护运行账本。`selection_frozen` 沿用专家正式产物，不自行判断或解除冻结。
   新的有界训练步骤在 `research_campaign.trial_minimum_costs` 按 `step_id` 绑定已采纳的 `minimum_trial_cost`，单位与父预算一致。校准依据和训练量保留在算力提案及 `training_spec`。短试验按校准、诊断或筛选的目的安排，正式训练按原目标和采纳规格进入计划。实际情况变化时重新采纳待执行步骤的估算，既有预留和耗用继续由 Runtime 管理。
2. 将 `reserve_experiment_trial`、`settle_experiment_trial`、`snapshot_experiment_ledger` 派发给 Runtime 的[内部账本模式](../../onescience-runtime/references/experiment-ledger.md)，不再派发独立账本技能。`reserve` / `resume_reserved` 提供目标训练步骤的准入、预算和配置指纹；`observe` 保持原作业，`reuse` 只引用原产物，`blocked` / `plan_only` 不训练。已有运行终态先结算，再处理重规划/重试。确认预留前快照核对未结算探索预留，只有模块在共享提交锁下确认未提交时才允许释放；原存储与身份不变。未知耗用不补零，编排器不另算余额或自行扩预算。
3. 每份 `execution_result` 照常记录 observation、产物引用和绑定身份。开发批次后按[开发反馈与历轮证据](#开发反馈与历轮证据)组织专业判断，再根据当前待办更新计划。达到本次试验或本批次的上限时进入复核，父预算及任务终态沿各自的交接规则处理。
   获准进行有界开发迭代且采用结构化判据的任务，在派发冻结及确认数据访问前，消费[冻结前检查](intent_followup.md#有界开发的冻结前检查)的最新回执。开发失守或协议要求专业复核时，按评测、诊断与专家提案的绑定关系补证、续试、晋级或回退。候选和参照沿本轮采纳的协议固定。
4. 实验分析说明由 Experiment Analyzer 交付，通用综合报告/报表由 Report Generator 交付，不默认审查；明确要求独立审查或冻结协议要求正式主张验收时，才拆为 Report Generator 编译 → Research Review 独立审查 → Report Generator 已审终稿。独立审查不重新评分、统计或规划改法。已审终稿仍绑定真实 `native_isolated` / `isolated_temporary` 回执；没有独立能力只保留待审草稿，不降低现有逐主张门限。各步骤只消费已验收依赖，编排器不自行裁决科学主张。

## 开发反馈与历轮证据

1. 将训练产物交 Experiment Evaluation 按已采纳规格评测单次实验，记录实际结构、策略符合性、效果、科学约束、资源及稳定性。接收正式评测后，将本次 `checks` 与原始要求及当前计划对应，确定尚缺的回执和待解决的专业问题。
2. 需要跨运行比较或误差诊断时，按现有动作交 Experiment Analyzer。用 `context_selection.artifact_ids` 从 Task State 选取当前正式评测、协议要求的固定参照、可核验的前序配置及回答问题所需的历史评测或分析。在 `task_context.relevant_artifacts` 交付这些引用，按问题附带运行配置、进度与独立单位证据。比较范围取决于协议、运行关系与允许的数据用途。
3. 有了足够证据时，将原目标、未达项、已试路线、当前单次评测、适用的历轮分析和 Runtime 预算事实交 Experiment Optimization。消费其补证、续训、变更路线、晋级或停止提案。涉及模型、数据或算力时，主控为对应专家组织当前意图及证据并融合方案，再按所需动作选择实际执行方。已有可执行规格时直接续接。每次接受回执后回到原目标与当前计划核对覆盖。

## 执行依赖与交付

已有权重/预测足以补测量时先派发 Experiment Evaluation 复评，再分析；无判别价值或预算不足按专业停止决定收束。激活采集/替换已退为 Primitives 的 `local-activation-patch` 工具，不注册或派发独立技能，不是默认诊断分支；明确专项动作时由编排器安排 Runtime 执行获准工具。

训练所需代码、运行和环境依赖按[统一交接](execution_handoff_contract.md#step-owner依赖建议与统一调度)由编排器派发，保留训练规格、试验/步骤/尝试和原作业引用。依赖完成后续接 Trainer，不重复准入、重提或把补依赖当训练成功。候选及确认协议冻结后不在原轮回流确认数据改候选；父目标仍有待办时按intent_followup.md组织后继研究规划。专业方确认新协议与未使用的独立证据、Runtime核验同一父预算后可开新轮；旧轮不解冻，不能换协议标签复用已使用测试。

只有用户目标包含证明决策方法价值时，才按专业提案组织诊断臂/分数臂的同预算比较。编排器保留方法臂、阶段和成本证据引用，不自设科学阈值或假定账本支持新成本单位；缺测量协议或计量能力时安排所需专业规划/实现或如实保留缺口。普通训练无需新增该比较。

沿用编译绑定 `research_campaign.evidence_compile: {step_id, attempt}` 和审查绑定 `research_campaign.review_dispatch: {task_id, step_id, attempt, context_mode, evidence_package_sha256}`。`validated_claim_ids` 和 `validated_claims_evidence_sha256` 只投影 Review 对独立观测的核验结果，`required_claim_ids` 沿用冻结计划。`narrow` 或 `request_control` 交回计划负责方处理，不直接加训，不使用已揭盲的确认集调整候选。冻结协议与主张条件详见对应资源及执行技能。

恢复迁移前的未完成任务时保留历史提案、观测和产物。重新派发仍未完成的规划到 Experiment Optimization；若终稿依赖旧编译者的回执，使用同一批获准输入和新输出目录由 Report Generator 重新编译，以新编译步骤绑定产物并重做独立审查。不能重编译或审查则只保留草稿；不得仅替换历史 owner、复用旧审查回执或放宽终稿门限。

退役入口的历史回执不改写：未完成的评分/实验评测在新计划映射到 Experiment Evaluation，预算动作映射到 Runtime，协议需求映射到 Experiment Optimization。保留原步骤/试验/尝试和输入指纹，按当前契约重建尚未派发的 handoff；不继续调用旧入口，不以重命名重新训练。旧激活专项仅在仍明确需要时通过获准工具动作恢复。

原 Data Analyzer 的 `compare_experiment_results`、`compare_short_trials`、`analyze_training_diagnostics` 动作在尚未派发的新计划/handoff 中映射到 Experiment Analyzer；原始数据分析和结构可视化继续映射到 Data Analyzer。已完成的历史回执与产物身份不改写，不因职责拆分重跑实验。

输出按当前动作取最小集合：普通报告默认一份，科研编译默认包/索引，已审终稿为报告与 `<stem>.outcome.json`。编排器读取后者中的科学判定与主张分类，保持原证据与审查绑定；回执只登记实际文件，不要求另附同内容 manifest 或主张列表。评分默认使用 `experiment_evaluation.json`，诊断/统计/协议需要时才要求逐样本产物；现有原生结果可引用复用。不得因精简文件而省略必需检查、失败分母或访问独立性核验。

## 父任务下的后继轮次

确认前的多次开发迭代沿用同一 `round_id` 与父预算，逐次登记不同的试验和评测。`open_round` 用于确认揭盲后已获准的新协议与新独立证据。

确认失败是当前轮次的科研观察，不自动结束父任务。主控消费正式checks与专业停止范围，按当前意图召回所需专家；不自行选择改法或改变测试范围。效果目标所隐含的持续办理授权不扩大用户指定的一次实验或仅规划范围。

next_round保存专业方案给出的round_id、parent_round_id、protocol、confirmation_manifest及需要的confirmation_reserve/minimum_trial_cost（后者由资源规格提供）。真实读取前经Runtime record_access登记原始样本身份manifest；缺历史访问事实先补证。open_round沿原task_id与总预算办理；回执campaign_projection由主控写回当前round_id/protocol/selection_frozen。旧协议、曝光和已用成本保留，旧任务不会因迁移再训练或恢复余额。

# 结果反馈后的意图识别与调度

首次形成意图画像，以及每次接受执行回执、专业提案或用户新约束后，使用本流程更新当前待办意图。它是调度规则，不是科研优化算法。只要求规划、代码或一次固定实验时，保持原交付范围。

## 识别当前需要办理的事项

首次识别召回所需的意图方面、交付和授权。新训练任务按入口规则确定 `training_mode`。有界开发的首轮计划先绑定 Experiment Optimization 的评测、预算和停止方案。已有完整执行规格时复用。缺专门能力或规格时保留缺口，并推进已具备条件的授权动作。

保留原用户目标、来源、允许变化和授权范围。以正式回执核对哪些事项已有完成证据，哪些仍待办理。计划步骤完成、executor 的 success、报告生成及 tier 交付只更新各自状态。持续办理继承原授权。

按已采纳的计划和原始要求核对三类证据。

1. **步骤回执**。按计划中的步骤、尝试、依赖和 `completion_criteria` 核对 `execution_result.status`、要求的产物与验证证据，更新该步骤状态。
2. **原始要求覆盖**。从 `requirement_ledger` 核对每项用户要求，沿已采纳规格找到相应的交付回执、`checks[].criterion_ref` 或其他适用的专业结论。要求报告某个度量时，核对是否按协议测量并报告。要求度量达到某个水平时，消费专业方对该判据给出的状态。联合条件的回执必须符合已采纳协议中绑定的候选、参照及数据角色。缺回执、`unknown` 和 `not_run` 的必需项保持待办，`violated` 保留专业负结果并进入反馈路由。
3. **父任务状态**。按原始范围核对必需交付、适用专业结论和证据门禁，或核对正式停止提案是否覆盖目标及仍未完成的要求。有继续动作时写入 Global Plan。工程步骤成功或报告已交付只更新其对应事项。科研判定由专业回执提供，编排器核对身份、适用范围、覆盖与依赖。

## 按当前意图选择下一步

**执行受阻时的上下文回溯**：当任务反复受阻、修复后仍无实质性进展或出现循环执行时，先在授权范围内检索当前任务中与障碍相关的方案、执行记录、已尝试的措施及其结果、产物和知识依据。即使历次报错不同，也要结合原始目标和已有证据分析可能的共同原因，重新判断当前方案是否可行，再决定下一步。避免只处理最近一次报错，或在条件未变时重复已证实无效的操作。沿用现有调度与恢复规则。

- 已有完整、有效且获准的规格：核对依赖，按[当前动作选择执行技能](#按当前动作选择执行技能)直接续接。有界开发每轮评测后的优化决策是下一阶段的依赖。
- 阶段内出现新的专业问题时，在 `assigned_aspect` 说明原始目标、当前问题和约束，按技能元信息匹配专家。有相关观察或产物时，随交接提供引用。专业判断确实依赖尚未完成的统计分析时，先派发分析。融合已采纳方案后再匹配执行方。
- 评测回执有 `violated` 时保留未满足条件。已有足够专业证据时交匹配专家判断。回执指出缺误差解释或统计证据时先派发相应分析。合法的负结果沿本分支续接。技术运行失败按原 owner 修复或恢复。
- 评测回执有 `unknown`、缺覆盖或缺绑定时，按回执补测、复核或补回执。必需项被标为 `not_applicable` 时，交 owner 核对适用范围与协议。只有原始输出时由评测 owner 产出专业回执，能复用合格预测与评分时直接复用。
- 分析回执提出依赖时，按 `observation.next_recommendation` 的动作、证据与恢复条件匹配下一 owner。具备决策所需证据时召回负责该专业问题的专家。
- 提案返回stop或空plan_fragment：核对其说明的范围是当前因素、当前轮次还是当前研究目标，以及是否提供相应预算、独立证据、可行性等依据。范围不明、遗漏原目标或与现有约束冲突时交回专业方澄清；不能自行驳回专业判断并指定新改法。
- 确认失败：本轮保持冻结，识别后继研究/独立证据规划需求。新研究条件由专家规划，预算由Runtime核验；不能用旧确认反馈在同一冻结协议下继续调参，也不能仅因本轮结束就自动结束父任务。
- 专业回执证明原始要求已满足且必需交付齐全时，按现有证据门禁结束。目标仍未达到且目标级专业停止依据成立时，交付当前成果并记 `partial`。预算型停止由 Runtime 核对剩余预算与最低有效后续成本。真实不可消除的外部阻断按现有规则记 `blocked`。

这里只匹配需求与能力，不在主控写入领域指标阈值、选型排名或训练策略。专家只返回专业动作及依赖，不指定execution_skill；正式执行方仍由主控选择。

### 阶段完成后的规划

多阶段任务进入新阶段前，先根据用户原始目标、当前约束和剩余交付识别下一阶段的意图。正常完成上一个阶段也触发这次规划。首轮计划已列出的后续阶段目标作为起点，具体做法在进入该阶段时确定。

1. 明确当前阶段需要解决的问题和预期产物。已有适用规格时，按它拆分后续步骤。
2. 当前阶段需要模型设计、数据方案或实验设计等专业判断时，将当前意图通过现有 `assigned_aspect` 交给对应专家。采纳提案后更新当前阶段及受影响的下游，再划分执行步骤。
3. 按单步流程派发和验收当前阶段。阶段完成后，用同一流程规划下一个阶段。

例如，首轮规划可以列出数据准备、模型与训练、评估交付三个阶段，并展开数据准备的具体步骤。数据准备完成后，重新识别模型与训练阶段的意图。需要设计结构时先召回 Model Design，再准备训练入口并交 Runtime 启动。模型与训练阶段完成后，再细化评估阶段。

### 按当前动作选择执行技能

1. 将当前步写成一个具体动作，明确已有输入和预期产物。父任务意图用于保留目标和约束，当前动作决定执行方。准备入口、启动入口和验收产物分别匹配相应职责。
2. 从完整的 executor 能力台账召回候选。先核对 `owns`、`not_owns` 与预期产物，再核对 `inputs` 和 `prereq`。领域和关键词辅助召回。职责匹配但缺少前置条件时，先办理对应依赖。获准启动业务入口时按编排技能的实际执行路由交 Runtime。
3. 多个技能分别覆盖不同动作时，按产物依赖拆成步骤。仍有歧义时，用用户约束、项目已有入口和当前产物核对动作范围。若仍无法选择，记录该步骤的歧义并推进其他就绪步骤。只有缺失信息会实质改变交付或执行范围，而且无法从现有信息确定时，才向用户确认。

## 状态与交接

更新intent_profile.intent_aspects时保留对应原目标和新观察的evidence引用；沿用已有requirement_ledger、completion_criteria及正式回执记录未完成项，不复制一套专业判据。所需技能、计划或依赖变化时修订Global Plan，并在events记录原因、证据与路由结果。旧计划和stop事件是历史，不能作为恢复后的无条件控制命令。

已采纳协议用 `checks[].criterion_ref` 表达必需判据组时，接受评分回执后及判定父任务终态前，用下列检查器核对覆盖。先按 [交接契约](execution_handoff_contract.md) 绑定当前步骤、候选、参照、协议与数据角色。每组只传同一绑定的评测，判据 ID 来自该组已采纳规格，SHA-256 来自正式产物引用。待补评分时可省略评测文件和散列，检查器会返回缺失项。

```bash
python "<orchestrator_dir>/scripts/check_professional_feedback.py" \
  --evaluation "<evaluation_file>" --sha256 "<artifact_sha256>" \
  --criterion-ref "<required_id>" --criterion-ref "<another_required_id>"
```

输出的 `pending` 与 `all_required_met` 来自 owner 已给出的状态。无有效覆盖时按上述路由继续。全组通过供现有完成门禁消费，停止理由、授权、证据身份及产物验收仍沿现有契约。未采用结构化判据组的任务沿其原验收契约。

### 有界开发的冻结前检查

首次试验前，从已采纳的专业协议登记 `research_campaign.development_contract: {path, sha256}`。其 JSON 含 `task_id`、`protocol_id`、已采纳规格的 `protocol: {path, sha256}`、`development_criteria` 和 `confirmation_criteria`。两组分别引用适用的科学目标与验收条件。Runtime 首次准入为当前协议锁定该引用。用户明确指定的设备类型可在适用规格中绑定 `accelerator_kind`。候选排序代理及数据覆盖检查按专业规格记录，仍保留所分配目标的逐项状态。轴、阈值和评测程序由专业 owner 确定。历史在途任务补绑已有协议和验收证据，已有正式冻结回执沿原引用恢复。

已获准有界迭代且采用结构化判据的实验，在由开发进入冻结前调用检查器的 `--pre-freeze` 模式。本地脚本和宿主交接都以该模式的最新回执为冻结依赖，单独的 `all_required_met` 只表示评分覆盖。传已绑定的当前开发评测及其散列，`spec_refs.data_role` 为 `development`。候选和固定参照均有权重文件时，从已采纳的产物绑定传 `--candidate-sha256`、`--reference-sha256`，核对评测中 `spec_refs.model.sha256` 和 `spec_refs.reference.sha256`。

协议声明 `pre_freeze_review_required: true` 时，在上述检查追加 `--require-development-review` 和两套权重散列。此时即使已声明的开发指标全过，也先取得 Analyzer 的开发诊断和 Optimization 的复核提案。诊断的 `evaluation.sha256` 绑定当前开发评测。传 `--development-diagnostic <诊断 JSON>` 和 `--diagnostic-sha256 <诊断散列>`，以及 `--development-proposal <提案 JSON>` 和 `--proposal-sha256 <已采纳提案散列>`。专家提案在 `pre_freeze` 中引用当前评测和所消费的诊断散列。协议可根据任务风险选用该复核，普通单次和固定实验沿原验收范围。

| `pre_freeze_action` | 编排动作 |
|---|---|
| `await_development_evaluation` | 获取当前开发评分并绑定回执。 |
| `expert_review_required` | 保持开发阶段。现有预测足以补证时先复评或分析，再将正式评测、诊断和资源证据交实验优化专家。 |
| `continue_development` | 按已采纳提案及授权派发下一项开发验证或补证。收到新评测后重新检查。 |
| `stop_development` | 核对专业停止范围和依据，保留未达项，交付当前可用成果。停止当前因素时继续核对父目标。 |
| `freeze_eligible`、`freeze_fallback` | 回到现有候选、协议、预算、冻结与访问登记的交接流程。回退分支继续保留失守项。 |

检查返回 `freeze_eligible` 或 `freeze_fallback` 后，持久化其对应的开发评测、候选、参照、诊断与提案引用，再提交冻结产物和登记确认访问。回退时冻结的是提案给出的合格回退权重。评测、诊断或权重身份变化后重新检查。过期、拒绝或缺证的提案交原规划方核对。回退选择与停止价值由专家给出。

每批结算后，在 `research_campaign.development_gate` 绑定当前协议与正式开发评测，过期提案仅保留在历史。运行 `check_professional_feedback.py review-development --workspace <output_root> --task-id <task_id>`，使用回执的 `settled_trials` 和预算事实，结合[历轮证据交接](research_campaign.md#开发反馈与历轮证据)组织复核。采纳提案后更新门禁中的提案引用，随复核提交提案所绑定的当前诊断。专业提案在 `pre_freeze.settled_trials` 绑定当前已结算试验。有可行后续步骤时将回执的 `plan_fragment` 融入计划并继续调度，随后重新核对。跨开发批次沿同一协议和账本累计预算。批次结束或达到局部试验上限时进入复核。

晋级或回退后通过下列命令提交冻结回执。提案提供 `planning_details.direction_decision.selected_model: {path, sha256}`。需要诊断时，给复核和冻结命令附加 `--development-diagnostic` 与 `--diagnostic-sha256`。用首轮契约核对覆盖，训练规格符合性沿已采纳评测协议检查。

```bash
python "<orchestrator_dir>/scripts/check_professional_feedback.py" commit-freeze \
  --workspace "<task_workspace>" --task-id "<task_id>" --output ".onescience/freeze-initial.json"
```

命令以最新回执校验逐项判据与文件散列。仅晋级或回退会写冻结文件。成功后将返回的 `freeze_receipt` 和 `selection_frozen: true` 一起写回 Task State，然后由 Runtime 登记确认样本访问。适配本地入口时，开发评分与冻结使用独立入口；最终确认 runner 只在校验冻结回执和 `record_access` 放行后打开确认数据。确认使用冻结的候选、参照和协议。现有固定训练入口按原交付契约执行。

停止提案在 `direction_decision.stop` 提供 `scope`（`factor`、`round` 或 `objective`）、`assessment_sha256`、`pending_criteria`、`reason` 和 `evidence` 引用。预算型 `reason_kind=budget` 附 `minimum_next_cost`、`budget_unit`，由账本核对。可行性型 `no_effective_action` 附 `examined_routes` 和各自的去向。授权、资源或证据受限时用 `constraint`，引用具体事实。

确认后在 `research_campaign.confirmation_evaluation` 绑定正式结果。未达项的后继专业判断引用该评测，有目标级停止依据时在 `stop_proposal` 绑定其提案。核对原始要求的覆盖、必需交付及适用的证据门禁后，运行 `check_professional_feedback.py close-campaign --workspace <output_root> --task-id <task_id>`。工具校验冻结身份、原确认判据和停止范围。若返回续接动作，按当前意图重选下一步。报告交付回执只记录报告步骤状态。

prepare_step_context.py可用context_selection投影：intent_aspect_keys选择当前相关方面，latest_observation=true仅带最新正式观察，campaign_round=true带当前round_id/protocol/selection_frozen。工具只投影当前事实，不识别意图、不选择技能或裁决科研条件；传入的current_intent/latest_observation/current_round过期时拒绝交接，需从当前Task State重建。专家规划仍使用planner_contract.md的输入；执行handoff可使用已选上下文。

不得因内部交接重新索取原授权。新轮次沿用原任务范围；额外预算、指定测试范围变更或其它需要用户选择的实质变化，不能从“持续完成目标”推导授权。

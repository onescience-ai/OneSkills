---
name: onescience-research-review
description: OneScience 按需科研证据独立审查执行技能。明确要求审查或冻结协议要求正式主张验收时，核对结论与证据及适用范围，给出限缩、补验或接受建议；不重复评分、统计分析或优化规划。
type: executor
capabilities:
  owns: [独立科研语义审查, 证据适配性核查, 结论范围建议]
  not_owns: [编译或修改报告, 单次实验评分与跨实验统计执行, 优化目标与训练方案规划, 补采外部证据, 补训, 发布决定]
  inputs: [step_handoff, claim_evidence.json, evidence_index.json]
  outputs: [execution_result, research_review.json]
  downstream: []
  prereq: [证据包已编译, 可读取获准的原始产物]
  intent_aspects: [research_review]
  operation_types: [review_research_evidence]
  artifact_types: [research_review]
  domains: [general, biology, earth, materials, cfd]
  trigger_keywords: [科研严谨性审查, 独立证据审查, 查验研究主张]
---

# OneScience Research Review

## 职责与输入

仅在用户明确要求独立审查，或已采纳冻结协议要求正式科研主张验收时由编排器调用。普通训练迭代、实验评测与统计报告不强制进入本技能；需要正式已审终稿时继续遵守独立上下文与证据包绑定，不能为省略审查放宽既有门限。

依据[交接契约](../onescience-orchestrator/references/execution_handoff_contract.md)独立执行，不沿用编译者的评价。证据编译由 Report Generator 完成，实验结果统计分析由 Experiment Analyzer 完成，原始数据统计由 Data Analyzer 完成；读取同一证据用于独立审查不等于重复执行分析。输入为编排器绑定的 `claim_evidence.json`、`evidence_index.json`、冻结主张/协议及获准原始产物。诊断驱动任务还读取已有诊断、训练差异、实际配置及比较证据；方法优势主张还需两种决策方法的冻结协议和全流程成本。通过现有证据引用和 `relevant_artifacts` 传递，不凭文档新增未实现的编译字段。

独立上下文与证据绑定由编排器按科研闭环安排。无法独立派发时保留待审状态，不能由编译者自审补出正式独立回执。不补外部证据、不修改报告、不自行调度专家或执行技能。

## 审查过程

先核对证据索引与包内 `evidence_index_sha256`，再按索引复核输入指纹；读取承重产物的数值、协议、数据角色和运行身份，而不是只读报告。逐条验证：问题是否可证伪，原始结果是否支持指标方向及幅度，对照是否隔离归因目标，样本/窗口/组是否独立，统计精度是否允许该主张，失败、转向和矛盾是否保留。

对 `scope_mismatch`（验证集泛化）、`failed_as_negative`（失败试验当否定）、`irrelevant_evidence`（文件确实存在但任务/因素不同）至少设为重大问题；无法读取、协议变更或重复不足时不得接受。不能仅用模型评分代替验证，也不得自行补实验。

### 按主张启用的审查项

- **诊断驱动改造或多轮主张**。核对诊断观测是否支持所列解释，后续改动是否引用该观测并实际生效，最小对照能否区分替代解释。核对冻结后的确认使用独立证据，并保留各轮主张、数据角色与真实负结果。允许验证未排名第一的因素，局部解释和开发集改善只支持其各自范围。确认失败时旧轮保持冻结，确认数据继续仅用于原协议的结论。
- **相对分数搜索的方法优势**。核查候选范围、初始信息、科学护栏、总预算和确认待遇可比性，核对诊断、复评、失败成本、无收益及停止记录、独立任务重复和不确定性。等效或非劣效需要专门证据，效率优势须覆盖全流程成本。

## 输出与后续建议

写 `research_review.json`：`evidence_package_sha256` 和 `claims`，总体 `summary` 仅确有需要时提供。每条含 `claim_id`、`decision=accept|narrow|request_control|reject|unreviewable`、`artifact_ids[]` 和非空 `reason`；存在具体问题时才提供 `issues[]`，`recommended_check` 在 `narrow`/`request_control` 时必填非空，其他情况无建议就省略。不再要求嵌套的 `decision_record.summary`。每个 issue 含唯一 `code` 和 `severity=minor|major|blocking`，所有主张必须恰好覆盖一次。`accept` 的引用覆盖该主张的证据与两组运行的配置、原始结果；不得引用未核验记录。只对同一证据包和原文有效；改写、数据或协议变化后重新审查。以正式 `execution_result` 返回文件及 SHA256；`success` 只表示完成审查交付，审查本身为 `not_a_result`。

交付前运行 `python scripts/verify_review.py <package> <index> <review> <artifact-root>` 检查覆盖与原始证据指纹；结构检查不能替代独立审查。正式 observation 提供按 A–D 规则核对数据、对照、结果和数值后实际通过的 `validated_claim_ids` 及 `validated_claims_evidence_sha256`。不凭 `accept` 名单补写通过项；探索证据即使通过质量核验也不是独立确认。

`request_control` / `narrow` 的建议说明要解决的证据缺口及可改变判断的观测，交回编排器组织专业重规划；不直接补训、不解除冻结。依赖可补齐时保留已核验部分与缺项；全部主张有正式裁决可表示审查交付成功，不能把 `success` 等同于所有主张获接受。数据、报告或协议变化后需绑定新包重新审查，不能复用旧 accept。

默认只交 `research_review.json` 与正式回执，不额外生成重复的主张列表或审查报告。缺省 `issues` 视为无已列问题，但有重大或阻断问题仍不得接受；省略可选摘要不降低指纹、证据覆盖、数据独立性和科学核验要求。

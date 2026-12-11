# Expert Planner Contract

专家规划技能是某一类任务或某个意图方面的专业规划器。它不直接执行代码、运行任务或安装环境，而是向 orchestrator 返回局部规划 proposal。

orchestrator 可以同时召回多个专家规划技能，收集它们的 proposal，再融合成一个全局计划。专家不是主控，主控始终是 orchestrator。

**专业规划与执行路由分离**：专家只描述当前方面的科学方案、动作需求、输入输出、依赖、约束和验收条件，不指定或建议后续由哪个执行技能承接，也不调用其他 expert / executor。`plan_fragment` 不填写 `execution_skill`、`next_skill` 或执行方名称。模型、算法、软件、资源与运行入口的选择属于专业方案，可以保留；它们不是执行技能的路由。资源知识仍可按 resource 契约按需召回。

## Intent Profile

orchestrator 在召回专家前，先基于用户请求和资源摘要形成意图画像：

```json
{
  "user_goal": "string",
  "domain_hints": ["earth", "biology", "cfd", "materials", "general"],
  "intent_aspects": [
    {
      "aspect_key": "paper_reproduction",
      "goal": "extract method and generate reproduction spec",
      "evidence": ["paper resource summary", "user says reproduce"]
    }
  ],
  "artifact_targets": ["spec", "code", "config", "runtime_result", "evaluation_report"],
  "operation_types": ["create", "adapt", "run", "diagnose", "evaluate"],
  "resource_candidates": []
}
```

`intent_aspects` 是专家召回的唯一驱动单位。orchestrator 必须逐个方面进行严格匹配，并为每个方面记录召回结果。`aspect_key` 只是轻量追踪键，不是强制全局 ID；如果没有稳定键，也可以仅保留 `goal` 和 `evidence`。

## Planner 召回输入

```json
{
  "task_state": {},
  "intent_profile": {},
  "assigned_aspect": {
    "aspect_key": "string|null",
    "goal": "string",
    "evidence": []
  },
  "available_resource_summaries": [],
  "latest_observation": {}
}
```

执行技能库存仅由 orchestrator 用于计划融合和正式路由，不作为专家规划的必需输入。旧 handoff 若含 `available_execution_skills`，专家不据此选择承接技能；编排不得把旧提案中的执行方指定直接当作已采纳路由，应按动作与产物重新匹配当前完整能力清单。

Model Design 的当前方面可携带 `current_design_intent`：当前目标、原始意图引用、已采纳的反馈结论及来源/适用范围/不确定性、现有模型、约束和允许变化；也可由既有输入字段表达同等内容。由编排器组织，不要求用户重填，不把统计现象升格成新的机制结论。初始与反馈再设计使用同一入口，不以实验优化为固定前置；新的追投判断或科学冲突仍回专业规划。

有专家间依赖时，可按下文传 `upstream_proposals`，其中每项只包含已接受的 `source_proposal` 引用和当前方面所需的结构化摘录。`assigned_aspect.evidence` 继续用于意图来源，不放完整 proposal 或规划数据。

orchestrator 还必须维护仅供内部校验的两块状态：`skill_metadata_discovery` 记录 `metadata_source`、`script_path`、`skills_roots`、`exit_code` 等实际运行证据；`executor_inventory` 记录 `all_executor_skills`、`read_executor_skills`、`missing_executor_skills`、`executor_inventory_complete`。其中 `all_executor_skills` 是当前轮次脚本发现的全部 `type=executor` 技能集合，`read_executor_skills` 是脚本已返回四类完整元信息并写入能力台账的技能集合。

## Planner Proposal 输出

```json
{
  "planner_id": "string",
  "covered_aspect": "string",
  "plan_fragment": [
    {
      "stage_id": "string",
      "goal": "string",
      "operation_type": "所需动作，不是技能名称",
      "depends_on": [],
      "expected_artifacts": [],
      "completion_criteria": [],
      "detail_bundle": {
        "bundle_kind": "implementation_spec|training_spec|validation_spec|runtime_contract|install_spec|generic",
        "payload": "当前动作的决定性专业规格"
      },
      "parameter_labels": []
    }
  ]
}
```

只交付当前方面需要的内容。`required_resources`、`fallback`、阶段 `risk_notes`、顶层 `resource_preferences`、`risks`、`conflicts`、`blocked_reason` 及 `planning_details` 有实际内容时再提供。顶层风险只写跨阶段影响；阶段风险不在顶层重复。`resource_preferences` 只补充未在已选方案中说明的候选比较/待验项。`plan_fragment: []` 可以表示仅规划、停止或当前方面无执行动作，仍按相应规则说明专业结论或范围。

不再输出主观 `confidence`。回退条件与动作统一放 `fallback`，不再另设 `fallback_detail`；验收标准及所需证据放 `completion_criteria`，不再另设 `acceptance_evidence`。既有记录保留原样，恢复时按内容归并，不让旧冗余字段重新成为必填。


**参数四态标签（B 层门禁，强制）**：`plan_fragment[*].parameter_labels` 是专家 proposal 的强制字段。proposal 中出现的每一个具体数字/参数/阈值/几何/工况/验收判据，都必须在 `parameter_labels` 中带 `confirmed_input`（用户已明确给出）/`literature_candidate`（来自文献候选，须附 `[n]` 出处与该文献 `domain_match`）/`pending_user_confirmation`（涉及科学范围/预算/关键约束/验收标准，须先请求用户确认）/`blocked_missing`（关键输入缺失，须 BLOCKED）四态标签之一。存在未打标签的裸数字时，该 proposal 直接判 REJECT，不得进入 `global_plan` 融合；此门禁不因「计划最终停在 BLOCKED」而豁免。`literature_candidate` 且来源文献 `domain_match=cross_domain` 的参数，只能作方法学参考，不得升格为本次任务的确定输入。

## 计划融合规则

orchestrator 对多个 proposal 做融合和优化：

- 保留覆盖用户目标所需的最小阶段集合。
- 按 `depends_on`、资源前置条件和 artifact 流向排序。
- 专家提案中的 `operation_type`、输入输出、前置条件与完成标准是路由需求；只有 orchestrator 在融合后的实际步骤中填写 `execution_skill`。专家未指定执行方不属于提案缺失。
- 合并重复 stage。
- 在合并后、生成最终 `global_plan` 前，必须通过元信息脚本读取 frontmatter 获取当前所有可用 `type=executor` 技能的 `name`、`description`、`type`、`capabilities`，形成 executor 能力视图。
- executor 能力视图从 `capabilities` 提取输入要求、输出产物、职责边界、明确不负责事项、下游交接对象、覆盖的专门原子动作和前置条件；不得添加来自候选技能正文的证据段落。
- 必须先做集合校验：`set(all_executor_skills) == set(read_executor_skills)`；若不相等，立刻计算 `missing_executor_skills`，设置 `executor_inventory_complete=false`，并停止后续计划融合、`global_plan` 生成与 `next_step` 选择。
- 若元信息脚本运行失败、executor 能力视图不完整、任一台账字段缺失，或只基于技能名称 / `description` 而未获取 `capabilities` 元信息，则根据脚本错误修复并重新运行，校验通过前不得继续计划融合或选择 `next_step`。宿主缺少原生元信息接口不是阻断条件。
- 上述全量技能列表和读取状态用于 orchestrator 内部校验与 Task State 记录，不作为默认前端输出内容；默认只向用户展示 inventory 汇总状态（例如 `executor inventory: 13/13 complete`），仅在 `executor_inventory_complete=false` 或进入阻断时展示 `missing_executor_skills`。
- 在合并后、生成最终 `global_plan` 前，必须按可调用 `type=executor` 技能做能力覆盖拆分。
- 如果一个阶段可由宽泛 executor 一次性完成，但阶段内部包含已有专门 executor 可执行的子动作，必须拆成多个阶段，并用 `depends_on` 串接 artifact 流。
- 如果当前 executor 能力台账中存在某个原子动作的明确 owner，该动作应进入对应 `executor_step`，不保留为 `orchestrator_step`。
- 原子动作拆分时，必须同时检查 executor 的 `capabilities.owns` 与 `capabilities.not_owns`，不能根据技能名称或 handoff 简写职责直接推断。
- 宽泛 executor 只负责生成或修改代码、入口、配置、脚本等前置产物；训练、推理、评估、运行、安装、数据构建等已有专门 executor 覆盖的动作必须交给对应专门 executor。
- trainer/coder 规范性示例：若 trainer 的 `capabilities.owns` 已声明训练策略、完整训练脚本内容生成与训练执行组织，而 coder 的 `capabilities.owns` 只含代码生成/修改，则训练核心决策和执行组织必须交给 trainer，coder 只承担落盘子动作。
- 示例：`生成模型并完成训练和推理` 不应作为一个宽泛 executor 的单阶段；应先查询当前可用的 `type=executor` 技能，再按职责边界拆成“前置产物生成阶段 + 训练阶段 + 推理阶段”等多个阶段，并用 artifact 依赖串接。
- 生成融合后的 executor_step 时，不得只保留 `goal`；必须同时提取与目标 executor 匹配的决定性细节，形成 detail bundle，并保留来源 proposal。
- detail bundle 只保留会影响执行结果的内容：如文件落点、接口约束、数据/张量语义、训练模式、checkpoint 语义、运行入口、配置证据、验证标准与 fallback 触发条件；叙述性背景和无关说明不得原样堆入 handoff。
- 如果两个 proposal 对科学方案、判据或资源契约冲突，保留来源和影响，带问题重新召回对应专家澄清；不能用主观评级替代证据与专业判断。授权或用户约束确有缺项时再补问，独立可执行部分继续推进。
- 如果一个 proposal 的阶段只在失败路径需要，放入 fallback，不进入主路径；若 fallback 会影响目标 executor 的执行边界，将触发条件保留到 detail bundle。
- 每一轮只选一个当前 `next_step` 执行；完成该步的 observation 与状态更新后，允许在同一 skill 内继续下一轮。每次选步前都必须基于最新 `Task State`、`observations` 和 `artifacts` 重新评估，而不是沿用旧计划文本。

### 模型生成方案融合

- 按 `assigned_aspect` 分配专家，保存各方面的召回依据。论文规格、模型与数据契约、计算预算和实验协议分别保留来源。复现关键模型事实时先获取 `reproduction_spec.md`，证据回传后再定依赖结构。
- 对候选记录约束、版本、证据、差异及回退条件。原生入口满足要求则 `direct_reuse`，跳过代码生成。需定制时用 `adapt` 或 `new_implementation`，只把需实现的文件和接口交 coder。承重证据不足时先补证据，路线保持未决。
- 按动作与产物去重。训练逻辑、代码落盘、运行和独立分析分别按能力分配步骤；技能提出的依赖由 orchestrator 正式派发，结果就绪后再续接原 owner。只保留目标步骤所需字段。张量、预算或指标有冲突时记录来源和影响，独立阶段可继续。
- 空片段按对应方面未覆盖记录。所有方面均无可融合片段且没有待处理的阻塞或补证时，按 direct step 条件继续。保留 `completion_scope`、`training_allowed` 和显式监控需求。

### 主张与对照融合

- 仅用于确需主张验证、机制归因或判别性消融的规划。对同一研究问题，形成意图画像时把路线与对应对照归入同一 `research_direction`（首轮）或 `research_followup`（有观测后）方面，不为该问题重复分配实验设计方面。已有明确主张时可直接分配 `ablation_design` 或 `baseline_comparison`，不额外召回路线规划。独立的数据、模型、算力或评测设计方面仍逐项匹配。
- `onescience-experiment-optimization` 在同一 `planner_proposal.planning_details` 保留适用的 `direction_decision`、`claim_questions` 与 `claim_comparisons`。`planning_details` 是可选的非执行 payload；其中承重参数使用同一 B 层规则，标签放 `planning_details.parameter_labels`。通过 `Task State.planner_proposals[].source_proposal` 指向当前规划版本的结构化回执。恢复或重规划重新解析已采纳的引用，不使用旧会话摘录；引用缺失、已替换或内容冲突时回规划。方向决定和对照映射不得用 `generic` 假阶段承载。
- `omit` 和未获准的建议只在来源 proposal 里，不进 `global_plan`、`plan_detail_store` 或 `next_step` 候选。仅规划时保留 `plan_fragment: []`、`completion_scope=spec_delivery`，有效 `planning_details` 计为规划覆盖，不因没有实验阶段转 direct step。仍须完成各请求方面的规划、处理影响交付的阻塞和冲突、验收要求的规格文件；不能完成则如实记录未决项。只需会话内交付或规格文件已交付时，不为生成空 Global Plan 进入执行；确需已有 owner 交付文件时，仅调度获准的交付步骤。禁止训练但明确允许分析或复评时，仍可派发已授权的非训练业务步骤。
- 实际阶段在 `source_proposals` 和 `plan_detail_store[].detail_provenance` 保留来源引用，只投影本步所需内容。`comparison_id` 只追踪对照，不是运行身份。仅在实际生效配置指纹、数据及切分、协议、评测器、配对种子、预算口径、阶段以及必要的初始化或 checkpoint 身份兼容时共享对应产物或执行阶段；不同阶段、独立重复或无法核验的身份不合并。同一运行可服务多项指标，每个 `(comparison_id, claim_id)` 的判据、范围和证据引用分别保留，不合并科研结论。
- 编排器将单次训练实验评测/固定预测评分映射到 Experiment Evaluation，原始数据分析映射到 Data Analyzer，跨运行统计与误差分析映射到 Experiment Analyzer，已有材料的综合报告与科研编译/终稿映射到 Report Generator；研究解释、优化目标和评测协议归 Experiment Optimization，结构方案按需映射到 Model Design。专家只给动作需求，不指定这些执行方。新训练仍走 Trainer 与原预算/预检/提交门禁，闭环绑定 `trial_step_ids` 并等待 Runtime 账本准入。编排不自定科学判据或新增必验主张，普通任务不自动进入两轮。

主张对照的实际分析、复评阶段将当前阶段的 `detail_bundle` 设为 `validation_spec`，其 `payload` 只含该阶段的评测协议和摘要：分析阶段保留所选对照行及正式证据 ID，复评阶段仅传冻结评测协议，不传规划矩阵。选步时记录 `active_step.claim_validation_stage_id`；规格、输入身份或所选主张变化时用新 `detail_bundle_id` 并重建 handoff。使用[步骤上下文投影](context_lifecycle.md)的 `context_selection.claim_validation_detail_id` 绑定冻结步骤的验证规格，按 `artifact_ids` 选择获准的产物。需要经过多个阶段的评测输入，保持各自运行身份，以 `depends_on` 等待正式回执后再构造分析阶段 handoff。

## 无专家召回时的 direct step

orchestrator 默认先按 intent_aspects 执行专家召回，并记录召回结果。标准流程是：

```text
intent_profile -> 按 intent_aspects 执行专家召回 -> 记录召回结果 -> 命中则收集 proposal / 未命中则进入 direct_step
```

如果没有召回到任何专家，则进入 `direct_step`。这表示当前任务是通用任务、单步任务，或当前专家体系尚未覆盖；前提是专家召回步骤已经执行并留下空结果记录。

进入 `direct_step` 后，orchestrator 应直接生成当前步骤：

```json
{
  "planning_mode": "direct_step",
  "planner_candidates": [],
  "next_step": {
    "goal": "string",
    "execution_skill": "string",
    "required_resources": [],
    "completion_criteria": []
  }
}
```

`direct_step` 仍必须使用 `intent_profile` 和资源摘要，不允许丢失 Task State。

## Planner 禁止事项

- 不要指定或推荐后续执行技能，不填写执行方字段；用动作、产物、依赖和验收条件表达需求。
- 不要自行召回其他专家或执行技能；跨方面的专业缺口交回 orchestrator。资源召回不受此条替代，沿用资源协议。
- 不要直接写代码、执行命令、提交任务或安装依赖。
- 不要绕过 `Task State` 自行延续上下文。
- 不要假设自己是唯一主规划者；只规划 `assigned_aspect`。
- 不要把未来所有步骤都写成必须立即执行的技能链。
- 不要在没有资源契约时猜测关键 shape、路径、参数或硬件事实。
- 不要只返回一个粗粒度 `goal` 就期待 orchestrator 或 executor 自行补全实现细节；凡是会影响目标 executor 执行结果的关键要求，都应进入对应 stage 的 detail bundle。

## 动态意图与有范围的停止提案

入口及每次正式observation后，按[intent_followup.md](intent_followup.md)更新当前intent_aspects，保留原目标和最新证据引用；已有完整有效执行规格时直接匹配executor，不重复召回专家。专业回执中的机制、改法和资源判断不由主控替代。

涉及继续/停止时沿用planning_details.direction_decision，按需说明scope（当前因素、当前轮次或所分配研究目标）、未满足项及依据。空plan_fragment不自动代表父任务完成；停止范围不明或与原要求冲突时交回专业方澄清。专家仍只返回动作与依赖，不指定执行技能。

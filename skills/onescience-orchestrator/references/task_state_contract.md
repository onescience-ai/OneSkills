# Task State Contract

`Task State` 是 orchestrator 跨多轮规划和执行的唯一事实源。任何规划、执行、观察、重试和结束判断都应围绕它更新。

专家原始提案只含专业动作、依赖、产物与验收条件，不指定或推荐执行技能；`global_plan`、`plan_detail_store` 和 `active_step` 的 `execution_skill` 均由编排器按能力映射后填写。执行技能的后续建议是 observation，不是已派发事件。需要补依赖时保留原步骤/尝试、已交付产物与恢复位置，正式派发与依赖结果均由编排记录；运行与账本沿原业务身份续接，不能因依赖修复重复预留或重提。

`research_campaign` 由当前意图确有有界试验或追投需求时创建，不要求用户点名“科研闭环”，也不扩展明确的单次实验或纯交付范围，见[科研实验闭环的编排交接](research_campaign.md)。Task State 保留冻结协议、批准预算、阶段、证据绑定及 `trial_step_ids`（计划中需要账本准入的 Trainer 步骤身份）；试验与耗用由 Runtime 内部账本单独持久化，不存在另一个账本技能或编排余额。复用旧任务不更新遗留 `attempts`，正式回执继续用 `artifacts[].{step_id,attempt,produced_by,path,sha256}` 与 `observations[]` 绑定。

`intent_profile.training_mode` 记录获准训练任务的 `bounded_development` 或 `fixed_execution`，`training_mode_basis` 引用用户目标与范围约束。默认有界开发在首个试验准入前创建 `research_campaign`。恢复时从当前有效评测、已采纳决策及账本续接，保留同一任务、轮次和已发生的预算耗用。

初始化时按用户的最终交付目标设置 `completion_scope`。包含获准训练和科学评测的任务从初始化起使用 `scientific_result`，即使首个步骤只是站点或环境检查。单步回执按各自执行结果填写。Trainer 和 Runtime 根据任务范围与 `execution_flags` 校验训练授权。历史状态的范围录错时，由编排器核对原始请求后修正并记录依据，提交入口只校验已绑定的任务范围。

新业务执行或训练资源准备由 Runtime 承接，并使用任务级 `execution_site`。将 Installer 验证输出的 `binding` 原样登记，包含 `config_path`、两份回执路径、目标身份、执行三元组以及站点、请求和 Conda 摘要。运行参数保存在 `<task_dir>/.onescience/onescience.json`。受此绑定约束的活动步骤设置 `active_step.execution_site_required=true`、`active_step.execution_skill=onescience-runtime`。首次触发或换目标时刷新绑定，同一目标的其他步骤复用它。详见[执行站点与环境交接](execution_handoff_contract.md#执行站点与环境交接)。

`research_campaign.trial_minimum_costs` 以步骤 ID 对应已采纳的正整数最低有效成本，使用父预算的单位。它引用专业规格所需的执行量，供新 Trainer 预留核验。用户声明的总上限及来源与算力估算和实际采纳的账本额度分别记录。

有界开发的 `research_campaign.development_gate` 投影当前已采纳协议的 `protocol` 文件引用、`required_criteria`、`pre_freeze_review_required`，以及最新正式开发 `evaluation` 和已采纳 `proposal` 引用。引用格式为 `{path, sha256}`。评测或提案更新时替换对应引用。仅在[冻结提交](intent_followup.md#有界开发的冻结前检查)成功后，主控登记 `freeze_receipt` 引用并设置 `selection_frozen: true`。新确认轮次按新协议重新建立这些绑定。

## 状态结构

先确定 `task_id` 和业务产物根 `output_root`。使用 `python <runtime>/scripts/task_paths.py --workspace <output_root> --task-id <task_id>` 解析并创建管理目录。用返回的 `task_state_path` 原子读写状态，已有文件先校验任务身份。新任务使用 `.onescience/tasks/<任务标识>/task_state.json`，历史任务按匹配的 `.onescience/task_state.json` 恢复。文件访问按[宿主与目标端权限](../SKILL.md#任务文件访问规则)执行。

返回的 `task_dir` 供 Runsite、Installer、Slurm 准备和 HPC 工具使用。站点配置和回执在 `<task_dir>/.onescience/` 下。业务代码、数据和本地 `local_work_dir` 可独立指定，远端工作目录来自 Runsite。SSH 使用站点绑定的端口和密钥路径。SCNet 可记录 `scnet_env` 绝对路径，密钥与令牌由凭证提供方保存。

作业生命周期、恢复、预算、冻结和报告工具以 `output_root` 为 `--workspace`，按 `--task-id` 选取状态。账本操作在输入 JSON 传 `task_id`，恢复也可从唤醒事件读取身份。

以下展示可用状态结构，按实际阶段记录；空的可选字段不要求预填。专家提案不保存 `confidence`，回退只有一份 `fallback`；旧状态中的冗余字段只作历史记录。

```json
{
  "task_id": "string",
  "status": "in_progress|complete|complete_with_caveats|blocked|partial",
  "user_goal": "string",
  "current_phase": "intake|planning|execution|observation|repair|tier_check|tier_escalate|step_timeout|validation|complete|complete_with_caveats|blocked|partial",
  "planning_mode": "direct_step|expert_proposal_synthesis|null",
  "domain_hints": ["string"],
  "task_family": "string|null",
  "intent_profile": {
    "domain_hints": [],
    "intent_aspects": [],
    "artifact_targets": [],
    "operation_types": [],
    "resource_candidates": []
  },
  "planner_candidates": [
    {
      "planner_id": "string",
      "matched_aspect": "string",
      "match_reason": "string",
      "status": "candidate|queried|received|merged|rejected"
    }
  ],
  "planner_proposals": [
    {
      "planner_id": "string",
      "covered_aspect": "string",
      "status": "received|merged|rejected|conflict",
      "source_proposal": "string"
    }
  ],
  "skill_metadata_discovery": {
    "metadata_source": "skill_frontmatter_script",
    "script_path": "<installed orchestrator>/scripts/discover_skill_metadata.py",
    "skills_roots": ["<installed skills root>"],
    "command": ["python", "<actual script path>"],
    "exit_code": 0,
    "inventory_complete": true,
    "errors": []
  },
  "executor_inventory": {
    "all_executor_skills": ["string"],
    "read_executor_skills": ["string"],
    "missing_executor_skills": ["string"],
    "executor_inventory_complete": true,
    "user_visible_summary": "string"
  },
  "global_plan_version": 1,
  "global_plan_revision_history": [
    {
      "version": 1,
      "revised_at": "ISO8601",
      "revision_reason": "initial_plan|replan_after_failure|observation_driven|expert_replan|tier_escalate",
      "previous_version": null,
      "changed_stage_ids": [],
      "summary": "string"
    }
  ],
  "global_plan": [
    {
      "stage_id": "string",
      "goal": "string",
      "source_proposals": ["string"],
      "depends_on": [],
      "execution_skill": "string|null",
      "detail_bundle_id": "string|null",
      "status": "pending|active|done|failed|skipped"
    }
  ],
  "plan_detail_store": [
    {
      "detail_bundle_id": "string",
      "stage_id": "string",
      "execution_skill": "string|null",
      "detail_bundle": {},
      "detail_provenance": ["string"],
      "required_resources": [],
      "expected_artifacts": [],
      "completion_criteria": [],
      "fallback": "仅有实际回退条件时记录",
      "risk_notes": []
    }
  ],
  "active_step": {
    "step_id": "string",
    "attempt": 1,
    "goal": "string",
    "execution_skill": "string",
    "detail_bundle_id": "string|null",
    "detail_bundle": {},
    "status": "pending|running|done|failed|blocked|demo_pass|unverified",
    "result_identity": "research_result|engineering_demo|smoke_test|not_a_result|null",
    "step_wallclock_budget_seconds": 3600,
    "step_started_at": "ISO8601|null"
  },
  "resource_bindings": [
    {
      "resource_id": "string",
      "resource_type": "summary|knowledge|implementation_asset|contract|runtime|evaluation",
      "purpose": "string",
      "selected_by": "orchestrator|planner|executor",
      "status": "candidate|bound|rejected"
    }
  ],
  "artifacts": [
    {
      "artifact_id": "string",
      "path": "string|null",
      "kind": "spec|code|config|log|report|dataset|model|other",
      "produced_by": "string",
      "step_id": "string"
    }
  ],
  "observations": [
    {
      "step_id": "string",
      "attempt": 1,
      "source_skill": "string",
      "status": "success|failed|blocked|partial|step_timeout",
      "failure_category": "transient|environment|dependency|data|code|scientific|platform|unknown|null",
      "result_identity": "research_result|engineering_demo|smoke_test|not_a_result|null",
      "summary": "string",
      "missing": ["string"],
      "next_recommendation": "string|null"
    }
  ],
  "events": [
    {
      "event_id": "string",
      "timestamp": "ISO8601",
      "step_id": "string",
      "attempt": 1,
      "event_type": "step_started|step_completed|step_failed|step_timed_out|repair_attempted|retry_started|diagnosis_completed|tier_escalated|tier_fallback|plan_revised|decision_auto_made|observation_recorded|blocked|blocker_cleared|state_migrated|validation_rollback|user_confirmation|gate_hit",
      "source_skill": "string",
      "description": "string",
      "evidence": {}
    }
  ],
  "constraints": ["string"],
  "open_questions": ["string"],
  "completion_criteria": ["string"],
  "tiered_completion_contract": {
    "active_tier": "tier_0_smoke",
    "tiers": [
      {
        "tier_id": "tier_0_smoke",
        "description": "string",
        "checks": [
          {"name": "string", "status": "pending|pass|fail|skipped", "result": "string|null"}
        ],
        "status": "pending|running|pass|fail"
      }
    ],
    "resolution": "string",
    "deliverable_tier": "string|null"
  },
  "decision_policy": {
    "level_3_fallback_timeout_seconds": 300,
    "active_decisions": [
      {
        "decision_id": "string",
        "level": "level_1_reversible|level_2_scope_affecting|level_3_goal_altering",
        "description": "string",
        "status": "pending|resolved|timed_out",
        "resolved_by": "string",
        "fallback_used": false
      }
    ]
  },
  "exploration_budget": {
    "data_acquisition": {"max_attempts": 3, "used": 0, "max_wallclock_seconds": 600, "wallclock_seconds_used": 0},
    "speed_measurement": {"max_attempts": 2, "used": 0},
    "structure_probing": {"max_attempts": 2, "used": 0, "max_wallclock_seconds": 120, "wallclock_seconds_used": 0}
  },
  "step_wallclock_budget": {
    "enabled": false,
    "default_budget_seconds": 3600,
    "budget_multiplier_on_retry": 2.0,
    "on_timeout": "block_and_record"
  }
}
```

模型生成在 `planner_candidates` 记录方面、匹配依据及覆盖情况。对应 `plan_detail_store` 的 `detail_bundle` 和 `detail_provenance` 留存采用路线、候选及版本、适用限制、证据引用和回退条件。证据变化时随 Global Plan 修订。旧任务缺省这些信息时沿用仍有效的明确证据。

## 状态迁移

任务的目录要求按 [任务约束与产物目录](task_output_layout.md) 记入 `requirement_ledger` 及可选的 `task_layout`。进化步骤保存其所属的 `active_step.round_index` 并沿原步骤重试，共用的任务步骤省略该字段。

运行中的 `active_step` 可带 `in_flight_job`，字段见 [作业恢复约定](../../onescience-runtime/references/job-lifecycle.md)。挂起等待或产物待回收时保持 `in_progress` 和同一 `attempt`，保留既有预算。正式结果接受后清除引用。旧状态可缺省该字段。

```text
intake -> planning
planning -> execution
execution -> observation
execution -> step_timeout -> observation   (科研试验沿原尝试观察或结算)
execution -> step_timeout -> blocked       (普通任务等待具备恢复条件)
observation -> planning
observation -> repair
repair -> execution
observation -> tier_check
tier_check -> execution       (若当前 tier 未完成，继续执行)
tier_check -> tier_escalate   (若当前 tier 通过且需要进入更高 tier)
tier_check -> planning        (tier已可交付，但原目标仍有待办；更新意图与调度)
tier_check -> complete        (tier交付及原目标完成回执齐全，且满足证据门禁)
tier_check -> partial         (若 deliverable tier 部分通过且有回退产物)
observation -> validation
validation -> complete               (仅当所有 step result_identity=research_result + 所有验证 step PASS + 无未解除 blocked_missing)
validation -> validation_rollback    (D 层：任一验证 step 判 FAIL/PARTIAL，回退上游已标 PASS 的 step 为 UNVERIFIED/PARTIAL，写 validation_rollback event)
validation_rollback -> complete_with_caveats   (回退后仍有可交付的方法演示/脚手架产物，但无科研结论)
validation_rollback -> partial
validation -> complete_with_caveats  (验证未全 PASS 或存在 engineering_demo/smoke_test 身份 step，但仍可交付)
any -> blocked
blocked -> planning       (当前规则复核后 blocker 已消除或可通过重检/重规划恢复)
```

状态说明：
- `tier_check`：每步 observation 完成后，orchestrator 检查 `tiered_completion_contract` 中当前 active_tier 的各项 check 状态，更新 tier status，并判定是否需要 escalation 或可宣告完成。
- `tier_escalate`：当前层通过后，按正式规格、原目标、当前证据和计划依赖激活已具备条件的下一阶段。
- `partial`：任务未完全达成但仍可交付——通常发生在 Tier 2 失败/超时后回退 Tier 1 产物的场景。此时 `deliverable_tier` 指向实际交付的 tier。
- `validation_rollback`：D 层级联回退中间态。当验证类 step（网格独立性/能量守恒/可复现审计/指标对标等）判 FAIL/PARTIAL 时，orchestrator 自动把其上游所有已标 PASS 且被该验证覆盖的 step 降级为 `unverified`/`partial`，并写 `event_type=validation_rollback`。回退完成后按剩余可交付产物迁移到 `complete_with_caveats` 或 `partial`，**禁止**回退后再迁回 `complete`。
- `complete_with_caveats`：D 层门禁终态之一。普通任务按既有 `result_identity`、验证及输入规则降级，首行声明未产生科研结论。科研闭环按专用终态门禁判定；有独立确认主张时首行注明仅部分获确认并列出缺口，交付步骤的 `not_a_result` 本身不导致降级。该状态与 `complete` 互斥。
- `active_step.status=demo_pass`：C 层门禁态。step 产物自述或运行证据表明其为工程演示/冒烟（含 smoke、demo、simplified、toy、not suitable for production 等关键词），运行链路走通但**不构成科研结果**；`result_identity` 必须为 `engineering_demo`/`smoke_test`/`not_a_result`，禁止标 `done`+PASS，下游依赖其产物的 step 自动继承该身份。
- `active_step.status=unverified`：D 层回退态。step 曾判 PASS/done，但其下游验证 step 判 FAIL/PARTIAL，被级联回退；产物保留但结论待正式验证，禁止进入最终报告「关键发现/科研结论」段。

### 恢复与旧状态迁移

- `events` 和 `observations` 是追加式历史证据。旧事件中的 `action`、`description`、`blocked_reason` 不具备跨 worker 的命令效力，不能覆盖当前 `user_goal`、当前 worker assignment 或当前版本技能规则。
- 读取 `status=blocked` 的状态时必须重新验证 blocker。只有仍存在、当前流程无法消除的外部硬阻塞才继续 blocked；可重试、可重新召回、可重规划、规则已经修正或仅由旧版本策略造成的阻塞必须自动恢复。
- 兼容旧版资源访问状态：若事件含 `resource_asset_access_blocked`，或 action/reason 写有因资源访问而 `terminate/终止`，则保留事件用于审计，但将其标记为 `superseded_by_current_resource_contract`。丢弃没有正式 `resource_retrieval_result` 支持的资源内容和派生结论，保留与该偏差无关且有文件证据的有效产物；追加 `state_migrated` 与 `blocker_cleared`，设置 `status=in_progress`、`current_phase=planning`，再执行合法资源召回。
- 上述兼容迁移属于恢复同一任务，不改变目标、范围或权限。当前 worker assignment 与已保存的 `autonomous_mode`/连续执行授权已经授权继续，不得索要 `fresh execution`、`clear termination gate`、重发 prompt 或额外确认。
- 旧状态缺少 `status`、`current_phase`、`active_step` 等新版字段时按现有证据补齐最小结构；字段版本差异本身不是 blocked 原因。`task_id` 与当前任务不匹配时不复用该状态的控制字段。

## 更新规则

- 每次调用专家规划技能前，先提供当前 `Task State` 摘要。
- 资源召回返回后回到 orchestrator 主循环，继续生成 `intent_profile`；`resource_retrieval_result` 是中间观察，不是终点。
- 召回专家前，必须先记录由用户请求和资源摘要形成的 `intent_profile`。
- 专家召回步骤本身要留下状态痕迹；即使没有命中任何专家，也记录“已召回、未命中”的结果。
- `intent_aspects` 中的 `aspect_key` 只是轻量追踪键；没有稳定键时可以只保留 `goal` 与 `evidence`。
- 如果按 `intent_profile` 召回不到专家，设置 `planning_mode=direct_step`，并记录 orchestrator 直接规划的原因。
- 走专家规划时，设置 `planning_mode=expert_proposal_synthesis`，记录候选专家、已收集 proposal、融合后的 `global_plan`，以及与各 stage 对应的 `plan_detail_store`。
- 在任何计划融合、`global_plan` 生成或 `next_step` 选择之前，必须先写入 `executor_inventory`：记录当前轮次通过元信息脚本发现的全部 executor、已获取 `capabilities` 元信息并入账的 executor、差集 `missing_executor_skills`，并计算 `executor_inventory_complete`。
- 同时写入 `skill_metadata_discovery`，只记录真实脚本运行的 `metadata_source=skill_frontmatter_script`、路径、根目录、命令、退出码和 errors；不得伪造成功。脚本失败或元信息不完整时按 `skill_metadata_contract.md` 修复后重跑，不使用原生元信息接口。
- 历史“缺少原生元信息接口”阻断按新契约恢复：运行脚本成功后更新发现证据与 inventory、清除旧阻断并继续原任务，不要求 fresh execution 或用户重新授权；脚本实际报告的元信息错误仍须处理。
- `executor_inventory_complete=true` 的前提是 `set(all_executor_skills) == set(read_executor_skills)`，且每个已读 executor 都已写入证据化能力台账；若不满足，保持 `executor_inventory_complete=false`，不得继续规划推进。
- `user_visible_summary` 只保留面向用户的简短汇总，例如 `executor inventory: 13/13 complete`；完整列表默认只保存在 Task State 内部，只有 inventory 不完整或进入 blocked 时才向用户展开 `missing_executor_skills`。
- 只要 `intent_aspects` 命中多个专家，就默认按多专家 proposal synthesis 处理；不得在尚未收齐所有命中专家回执前提前定稿。
- proposal 融合后，不仅要写入 `global_plan` 骨架，还必须为每个 executor_step 写入按目标 executor 裁剪后的 detail bundle；不得只保留阶段 `goal`。
- 选择 `next_step` 时，必须同时选出对应的 `detail_bundle_id` 和 detail bundle 内容，写入 `active_step`。
- 主张对照的分析或复评另记 `active_step.claim_validation_stage_id`，取当前 `global_plan[].stage_id`，不从 `step_id` 推断。切换到普通步骤时不继承此字段。
- 若当前 `active_step.execution_skill` 非空，则该步骤视为 executor-owned；在收到对应 executor 的 `execution_result` 之前，orchestrator 不以自身 direct tool 结果替代该步骤，也不绕过该 owner 推进后续步骤。
- 每次调用执行技能后，先进入 `observation`，再写入 `artifacts` 和 `observations`；只保留正式 execution_result 的必要字段和文件引用，不把技能正文、references、内部日志、完整执行转录或 `active_skill_context` 写入 Task State。临时技能上下文由宿主请求组装层维护，并在结果持久化后的下一次模型请求卸载。随后可在同一 orchestrator 循环中选择下一步继续执行。
- `partial` 记录已完成部分、缺失项、残余风险和下一步建议，并默认回到 `observation -> planning`。
- `failed` 记录失败证据，再由规划阶段决定进入 `repair` 或 `blocked` 分支。
- `repair` 针对最新 `observation` 生成新的修复步；若沿用原阶段骨架，也要重新核对对应 detail bundle 是否充分。
- 用户新增约束时，追加到 `constraints`，不要覆盖原始 `user_goal`。
- 原用户目标的适用 `completion_criteria`、专业验收回执和必需交付全部满足，且通过证据门禁后才进入 `complete`。`tiered_completion_contract` 只判定分层交付与升级，不取代原目标验收；仍有待办时按 [反馈后的意图调度](intent_followup.md) 保持 `in_progress`。预算型收束未达标记 `partial` 并引用正式停止依据；真实不可消除的外部阻断才记 `blocked`。
- 每次启动或上下文恢复都要复核 blocked 条件；条件变化也包括资源重新检索成功、依赖已补齐、当前技能规则允许恢复以及旧策略已被替换。不得仅因历史 event 中出现 `terminate` 就保持 blocked。
- `Task State` 是选择下一步执行的唯一事实源；在更新后的 state 上必须重新选择 `next_step`，不得沿用旧计划文本或旧 handoff 直接继续执行。
- 每次 `global_plan` 发生结构性修改（非简单状态更新），必须递增 `global_plan_version`，并追加一条 `global_plan_revision_history` 记录。
- 每次调用 executor 前、收到结果后、进入修复/重试/超时/阻断/tier 变化时，必须写入一条 `event` 记录到 `events` 数组。

## 分层完成契约判定规则

当 `tiered_completion_contract` 被初始化后，任务完成判定按以下规则：

1. orchestrator 在每步 observation 完成后，遍历当前 `active_tier` 的所有 checks，根据执行结果更新各 check 的 `status`（pending → pass / fail / skipped）。
2. 当当前 tier 的所有 checks 已无 pending 状态：
   - 全部 pass → 当前 tier status 标记为 `pass`，然后判定 escalation：
     - 核对当前层可支持的结论与原任务待办。下一阶段条件具备时继续派发，尚缺的条件按当前计划补齐。
     - 按原目标和正式规格核对专业回执及交付物，齐全才进入 `complete`。
   - 有 fail → 记录失败与适用的级联回退；有 `fallback_tier` 时更新可交付层及缺口。按当前意图安排修复、补证或专业规划，不由回退自动结束父任务。
   - 无法继续 → 依专业停止依据与 Runtime 事实区分预算型 `partial` 和真实外部阻断 `blocked`，保留未满足项。
3. `completion_criteria` 与原目标始终有效；tier 结果只更新层级状态。任务终态必须同时消费原目标专业回执和证据门禁，不能靠修改 tier、生成报告或切换状态标签绕过未完成事项。

## 决策分级策略

`decision_policy` 定义了 autonomous_mode 下的决策处理方式：

| 级别 | 判定条件 | 策略 | 示例 |
|---|---|---|---|
| level_1_reversible | 决策可回退、不影响最终目标 | auto_choose_first | 先训练哪个模型 |
| level_2_scope_affecting | 影响范围但不改变核心目标 | auto_with_log | 数据子集大小调整 |
| level_3_goal_altering | 涉及核心目标变化或外部资源硬阻塞 | block_and_escalate | 数据替代方案选择 |

当 level_3 决策被阻塞（blocked）时，orchestrator 写入 当前任务的 `task_state_path`，包含决策选项和 fallback 配置。若 wallclock 超过 `level_3_fallback_timeout_seconds` 无人响应，自动使用 `fallback` 选项解除阻塞。

## 探索预算

`exploration_budget` 限制了 autonomous_mode 下数据探索类步骤的最大尝试次数和耗时：

```yaml
exploration_budget:
  data_acquisition:
    max_attempts: 3              # 不同方案的数据获取尝试上限
    max_wallclock_seconds: 600   # 最大探索墙钟时间（秒）
    on_exhausted: "report_blocker_and_proceed_with_fallback"
  speed_measurement:
    max_attempts: 2              # 测速最多 2 次
    on_exhausted: "use_last_measured_value"
  structure_probing:
    max_attempts: 2              # 文件结构探测上限
    max_wallclock_seconds: 120
    on_exhausted: "skip_and_mark_unavailable"
```

orchestrator 每次执行探索动作前，检查对应类别的预算余额（attempts used < max_attempts 且 wallclock_seconds_used < max_wallclock_seconds）。预算耗尽的类别不得再发起探索，直接按 `on_exhausted` 策略处理。

## Direct Step 与专家融合

`direct_step` 用于未召回到专家的通用、单步、低歧义需求，或当前专家体系尚未覆盖的需求。它仍然必须记录资源候选和 step spec，但不需要 `planner_proposals`。

`expert_proposal_synthesis` 用于多阶段、多资源或需要领域判断的需求。该模式必须保存：

- `intent_profile`
- `planner_candidates`
- `planner_proposals`
- `global_plan`
- `plan_detail_store`
- 当前从 `global_plan` 中选出的 `active_step`（含 detail bundle 引用或当前细节内容）

## Global Plan 版本控制

`global_plan_version` 和 `global_plan_revision_history` 用于追踪计划的演进过程：

- 初始生成 Global Plan 时，`global_plan_version` = 1，写入首条 revision_history（`revision_reason=initial_plan`）。
- 每当中途发生计划修改（observation 驱动的重规划、专家 re-plan、失败后调整、tier escalation 等），递增 `global_plan_version`，并追加一条 `global_plan_revision_history` 记录。
- `revision_reason` 枚举：
  - `initial_plan`：首次生成
  - `observation_driven`：observation 后发现需要调整后续步骤
  - `replan_after_failure`：执行失败后的重规划
  - `expert_replan`：专家技能主动建议的调整
  - `tier_escalate`：tier 升级触发的计划扩展
- 每次 plan revision 时，`changed_stage_ids` 记录本轮被修改的 stage_id 列表。

## Failure Taxonomy（失败分类与分策略处理）

当 executor 返回 `status: failed` 时，`observation.failure_category` 用于指导 orchestrator 选择后续策略：

| failure_category | 含义 | 推荐策略 | 示例 |
|---|---|---|---|
| `transient` | 临时性错误（网络超时、资源短暂不可用等），重试大概率恢复 | `retry_with_backoff`：指数退避重试，最多 2 次 | 网络波动导致下载失败 |
| `environment` | 运行环境问题（缺依赖、conda 不可用、CUDA 版本不匹配） | `delegate_to_installer`：委托 onescience-installer 修复环境 | torch 版本不兼容 |
| `dependency` | 外部依赖缺失或不可达（数据源不可用、API 返回错误） | 组织可补依赖并续接原 owner；确实不可取得时才 `blocked` | 数据源 URL 失效后核对可用正式来源 |
| `data` | 数据问题（格式错误、字段缺失、数据损坏） | `retry_re_fetch`：重新获取数据后重试 1 次，失败则 block | 数据集校验和不匹配 |
| `code` | 代码逻辑错误（实现偏差、接口不匹配、语法错误） | `delegate_to_coder`：委托 onescience-coder 修复后重试，最多 2 次 | 冒烟测试 forward_pass 失败 |
| `scientific` | 科学问题或合法实验未满足目标；须区分可研究的负结果与真实不可行 | 携正式评测/诊断回专业规划，不无改动重跑；专业依据证明不可消除的可行性阻断才 `blocked` | 指标未达后研究失守条件与可行后续 |
| `platform` | LLM 平台侧问题（推理超时、skill 调用挂起、上下文溢出） | `block_and_retry_once`：阻塞后重试 1 次，仍失败则 block | executor 调用无响应 |
| `unknown` | 无法自动分类的未知失败 | `block_with_diagnosis`：暂停，执行诊断后根据诊断结果再判定 | — |

当 `autonomous_mode: true` 时，在原授权与约束内执行上述策略。技术重试达到上限时保存失败证据；`scientific`/`dependency` 标签本身不是阻断依据，仍须区分专业续研、依赖补齐与真实硬阻断。原范围内可继续的事项不重新索取授权。

## 步骤级超时预算（Step Wallclock Budget）

`step_wallclock_budget` 为 autonomous_mode 下的每个 executor 步骤提供墙钟时间保护：

- `enabled`：是否启用步骤超时。autonomous_mode 下默认 `true`。
- `default_budget_seconds`：默认单步骤墙钟预算（默认 3600 秒 = 1 小时）。orchestrator 在创建 `active_step` 时根据该步骤的预估耗时写入 `active_step.step_wallclock_budget_seconds`。
- `budget_multiplier_on_retry`：普通超时恢复重新执行时使用的墙钟预算乘数，默认 2.0。科研试验的账本预算由准入回执绑定。
- `on_timeout`：现有配置值 `block_and_record` 沿用。记录超时事件后，实际状态和恢复动作按[步骤超时与恢复](autonomous_mode_details.md#步骤超时与恢复)分流。

orchestrator 职责：
1. 在执行 executor_step 前，根据 `global_plan` 中该步骤的预估耗时设置 `active_step.step_wallclock_budget_seconds`，并记录 `step_started_at`。
2. 若 executor 调用返回时墙钟超过当前尝试的 `step_wallclock_budget_seconds`，记 `step_timeout` 及 `step_timed_out` event，按同一[超时规则](autonomous_mode_details.md#步骤超时与恢复)处理当前尝试及后续恢复。

## Event 序列

`events` 数组为任务执行提供细粒度的结构化事件追踪，补充 `observations` 的步骤级摘要：

- 每个 event 记录 `event_id`（全局唯一）、`timestamp`、`step_id`、`attempt`、`event_type`、`source_skill`、`description`、`evidence`。
- orchestrator 在以下时机写入 event：
  - 调用 executor 前：`step_started`
  - 收到 execution_result 后：`step_completed` / `step_failed` / `blocked`
  - 检测到步骤超时：`step_timed_out`
  - 进入修复流程：`repair_attempted`
  - 开始重试：`retry_started`
  - 诊断完成后：`diagnosis_completed`
  - tier 升级/回退：`tier_escalated` / `tier_fallback`
  - 计划修改后：`plan_revised`
  - 自动决策后：`decision_auto_made`
  - observation 写入后：`observation_recorded`
  - 旧状态兼容迁移后：`state_migrated`
  - 复核确认 blocker 已消除后：`blocker_cleared`
- executor 可以通过 `execution_result.events` 回传其内部的子事件（如内部重试、内部修复），由 orchestrator 合并到 `Task State.events` 中。
- `events` 中的内容写入当前任务的 `task_state_path`，归档时随 state 一起保存。

### 报告交付与当前模型设计意图

通用报告动作 `generate_report` / `export_report_tables` 及条件科研动作 `compile_research_evidence` / `finalize_research_report` 由 Report Generator 承接；Data Analyzer 保留原始数据分析记录、统计和图形产物，Experiment Analyzer 保留实验结果分析记录、统计和图形产物。正式 `research_campaign.evidence_compile` 绑定当前 Report Generator 的实际编译步骤及尝试，不能把旧 Analyzer 回执改名。旧任务要生成已审终稿时，以相同获准输入重编译到新目录、登记新回执并重新独立审查。历史观测原样保留，不能迁移成新科学结果。

Model Design 的当前设计意图保留原用户意图及已采纳反馈结论的产物引用，可放入规划输入 `current_design_intent` 或等价既有字段；保存所用提案版本与来源，恢复时不能只用旧会话摘要。编排器只组织意图与调度，不自行生成科学结论；结构规格由设计专家产出。

报告清单为可选导出物，不作为科学验收权威。终稿的结构化 `<stem>.outcome.json` 登记为 `research_outcome` 产物，编排器读取并核对其来源与本次步骤绑定，再按原逐主张规则投影必要判定。`scientific_criteria_met` 和各类主张列表不要求同时复制到 manifest、回执和多个状态摘要；Task State 保留恢复/终态必需的绑定与判断，详情沿产物引用读取。

## 反馈后的待办与研究轮次

每次接受正式回执后按[intent_followup.md](intent_followup.md)更新intent_profile及证据引用。沿用completion_criteria、requirement_ledger、observations和events记录原目标与待办，不复制专业判据或预算余额。动作success、tier可交付、报告生成均不能关闭仍有violated/unknown的用户目标；合法科研负结果与技术失败分开。

research_campaign可带round_id（旧记录缺省initial）。protocol与selection_frozen是当前轮投影；next_round只绑定已采纳专业方案、独立证据和资源规格。Runtime的open_round成功后，编排器按回执campaign_projection更新这三个字段并移除已执行的next_round，再派发后续动作；回执丢失时重放相同open_round可恢复，不解冻旧轮或新建总预算。完整rounds与evidence_accesses仅由Runtime账本维护，不复制到Task State。

tier_check通过后返回原目标待办核验；完成回执齐全才complete，有后续事项保持in_progress。预算型收束未达标记partial并引用Runtime与专业停止依据；真实外部阻断才blocked。

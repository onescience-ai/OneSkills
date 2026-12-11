# 科研试验账本契约

本契约由 Runtime 的内部 `experiment_ledger.py` / `experiment_admission.py` 模块实现，不注册独立账本技能。预算分配及追投属专业方案，实际预留、耗用、去重和结算归 Runtime；编排器只保存批准策略与正式回执引用，不维护另一份余额。

Task State 提供当前 `task_id`、执行授权、`completion_scope` 及已采纳的 `research_campaign: {protocol, budget, selection_frozen, trial_step_ids}`。`trial_step_ids` 载明计划中需账本准入的步骤，已有试验记录仍绑定原步骤。`protocol` 包含 `protocol_id`、`exploration_split`、`confirmation_split`，`budget` 包含 `unit`、`cap`、`confirmation_reserve`。本地直跑和本地或 SSH Slurm 均支持 `wall-seconds`，每个预留至少 60 秒，Slurm 按整分钟施加时限，详见 [Runtime 账本](../../../../../onescience-runtime/references/experiment-ledger.md)。预算与协议冻结后不可静默修改，获准后继轮次使用同一父预算和未使用的独立证据。

`reserve` 请求给出 `trial_id`、当前业务 `step_id`、从 1 开始的 `attempt`、`stage: exploration|confirmation`、`protocol_id`、`split_id`、`configuration_fingerprint`、`max_cost`、`budget_unit`。配置指纹绑定生效配置、种子、代码、数据与评测身份。重试继承试验及步骤身份，显式带批准的 `retry_authorized=true`。同配置的新名字不算新试验；用原记录复用或续接。

新有界 Trainer 步骤在 Task State 的 `research_campaign.trial_minimum_costs[step_id]` 绑定已采纳的最低有效成本。Runtime 将该值和作业上限一起核验并绑定准入。已有准入沿原回执恢复。

只在 `reserve`/`resume_reserved` 下把 `campaign_admission`、`campaign_budget` 和配置指纹传给 Runtime。回执是权威本地记录的绑定，不是任意工作区或用户的签名凭据。`observe` 保持原作业，`reuse` 只引用既有结果；`blocked`/`plan_only` 不提交。Runtime 只对计划标记、账本绑定或携带准入字段的步骤要求试验回执；同一任务内的普通训练仍走原提交路径，不绕过任务训练授权。试验用原任务、步骤、尝试、通道核验，不能改渠道规避时限。

`settle` 消费 `{trial_id, attempt}` 对应的 Runtime 记录。运行失败保留退出信息、来源、日志和产物引用，研究身份为 `not_a_result`。已知的终态耗用即时计入账本（超预留也计实际）；明确的提交拒绝结算为零。成功但尚未回收产物时记为 `collecting`：只观察原作业，不重试、不复用为结果。运行完成不自动等同于结果可比或科学通过。

探索阶段关闭后，或请求明确传 `release_if_unsubmitted: true` 放弃该尝试时，`settle` 只在共享提交锁内确认仍为 `reserved` 且从未持久化 Runtime 作业记录，才以零耗用记为 `released` 并撤销旧回执。仍在运行、提交状态不明或耗用未知时维持预留；不能用释放代替取消或作业恢复。

`snapshot` 返回协议、冻结状态、耗用、剩余和尝试的原作业引用。唯一写入方是 Runtime 内部账本脚本，按 task 隔离并原子更新；模块迁移保留原存储路径和锁，首次访问迁入遗留 `research_campaign.attempts`，不回写旧账本或替换作业身份，不重复提交。旧作业沿原记录观察，尚未提交的原预留先重取回执。源机制来自 `karpathy/autoresearch@228791f` 的逐试验记录，单写入方、硬准入和恢复是 OneSkills 适配。


## 同一父预算下的后继轮次

Runtime的research_rounds.md与campaign_rounds.py实现open_round/record_access；预算账本仍只有experiment_ledger.py一个写入口。旧记录缺省round_id=initial且旧receipt字段不变。rounds保留不可变协议和冻结状态，顶层protocol/selection_frozen投影当前轮；Task State的next_round绑定专业方案，成功回执campaign_projection由编排器写回后再dispatch。

open_round要求父轮冻结、原作业/预留已终态且真实耗用结算，父确认曝光已登记，新protocol和稳定样本身份不重用已知训练/开发/确认数据；新确认样本manifest指纹须正确。当前development_manifest可另核验交集。confirmation_reserve/minimum_trial_cost由专业规格提供，所有轮次累计同一cap，旧确认成本不能抵扣新轮确认预留。重复相同open_round可恢复投影，不解冻、不新扣款；预算或旧协议不能改写。

record_access输入access_id、round_id、role=training|development|confirmation和manifest={path,sha256}；manifest含稳定dataset_id和canonical sample_ids。确认访问需冻结；与其他角色/轮次曝光冲突仍保存事实并阻止后续准入。只核验已声明样本身份与指纹，不替数据owner证明来源、访问历史完整或统计独立性。

reserve的新轮请求携round_id；owner可明确为onescience-trainer、onescience-infer或onescience-runtime，以同账本记录训练、获准推理和检查成本。训练仍需training_allowed，非训练需明确execution_allowed或未撤回的执行授权，execution_allowed=false优先禁止全部新执行。owner必须与运行回执一致；改owner不能改变获准动作。原生Slurm、wall-seconds、硬时限和未知耗用规则不变，不宣称新增多卡/费用计量能力。

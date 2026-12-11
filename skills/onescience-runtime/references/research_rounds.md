# 同一父预算下的后继研究轮次

本分支由专业方案及编排器正式派发，Runtime只核验身份、访问声明、资源和成本，不判断下一改法或科学独立性。适用于已有研究确认后原目标仍有待办的情况；明确的一次实验、仅规划或禁止执行不因此扩展。

## 现有账本与新增动作

沿用原task_id、experiment-ledger路径及共享锁。单轮旧账本缺省round_id=initial；原回执未带round_id/owner时保持原字段，不改散列、不重训或恢复余额。rounds保存不可变协议及单向冻结状态，当前顶层protocol/selection_frozen仅为活动轮投影。

`record_access`在真实数据首次读出/进入决策前登记保守曝光。输入access_id、role=training|development|confirmation、manifest={path,sha256}，可带round_id；manifest为工作区内JSON：dataset_id是稳定数据源/版本身份，sample_ids是非空、无重复的canonical原始观测/分组字符串。时间任务覆盖所有输入与目标，关联组不能靠窗口名或别名隐藏重叠。实际数据执行方提供这些事实；Runtime核验manifest指纹和已声明样本交集，不扫描原始数据，也不能证明调用方遗漏的访问或伪造的来源。

相同access_id与内容重复登记可复用，不能改绑。确认访问要求该轮已冻结。新轮预留的确认样本若以其他角色暴露，事实仍入账并返回confirmation_evidence_exposed；不得继续相应读出/训练/确认。后续准入也会拒绝，不能通过一次失败操作抹除曝光。遗留任务缺确认访问事实时先由数据/评测owner补证，不默认历史测试未使用。

首次确认访问覆盖本地直跑和既有文件读出。编排器携原确认角色、冻结身份与样本 manifest 派发 `record_access`，实际读取步骤消费本轮正式回执。后继决策需要计量时，`snapshot` 回传原父任务的已用、已预留和余额及其单位，结合最低有效动作和确认预留核验准入。数据曝光、实际资源计量和科学判断分别沿现有回执处理。

## open_round与恢复

编排器在Task State的research_campaign.next_round绑定已采纳方案，open_round请求须与其完全一致（额外task_id只用于任务核对）：

- round_id、parent_round_id：新身份与当前父轮，不能复用旧身份改协议。
- protocol：新protocol_id、exploration_split、confirmation_split；两角色不同，协议身份不与旧轮重合。
- confirmation_manifest：新确认样本身份manifest；可另带development_manifest检查当前开发重叠。
- confirmation_reserve：本轮确认预留，缺省继承原预算的预留值；父budget.cap/unit始终不变。
- minimum_trial_cost：资源专业规格给出的最低有效后续成本，开新轮时必填。账本仍按平台支持的预留粒度核验实际可用金额。

父轮必须已冻结，原预留/作业全部终态并结算真实耗用，且有父轮确认曝光记录。新确认样本不能与任何已登记的训练、开发、确认或旧轮确认预留重叠。Runtime按规范样本身份比较，换protocol/split标签不解除交集；来源和历史覆盖是否充分仍需专业事实支撑。确认预留加最低后续成本超过父余额时返回insufficient_budget；无执行授权时plan_only。整体execution_allowed=false优先禁止运行；training_allowed=false仍禁止训练。

成功返回action=opened及campaign_projection={round_id,protocol,selection_frozen}。Runtime不写Task State；编排器必须持久化此投影并移除已办理next_round，再派发reserve等后续动作。若open_round后回执/状态更新丢失，重放相同请求返回reuse及当前投影，不新增轮次、预留或成本。普通动作遇投影不一致会拒绝，不能用旧状态启动新作业。

new trial的reserve携带活动round_id，继续使用原trial/step/attempt/配置指纹绑定。当前确认预留只由本轮确认支出抵扣；旧轮确认支出不能消耗新轮的预留。所有轮次实际耗用和在途成本仍从同一总上限扣除。

## 非训练GPU动作的同账本准入

reserve可明确owner=onescience-infer或onescience-runtime，将获准推理、预检/诊断的实际开销计入同一账本；缺省owner仍为onescience-trainer并保持旧回执兼容。owner必须与最终运行回执一致。非训练动作需execution_allowed=true或已有未撤回的训练执行授权；显式execution_allowed=false优先禁止全部新执行。禁止训练不能通过换owner运行训练，实际动作与已批准规格一致性仍由业务owner和评测核验。

这些动作沿用 [Runtime 账本](experiment-ledger.md) 中的硬时限、指纹、去重和真实终态结算。派发前仍核对 preflight 和业务 manifest。单卡固定拓扑可按协议对应卡秒，多卡或费用按实际计量能力办理。拒绝、未知成本和产物收集沿原生命周期处理。

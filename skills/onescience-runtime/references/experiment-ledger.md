# Runtime 内部的科研试验预算账本

消费编排器 handoff 的 `inputs.ledger_action` 与 `inputs.candidate_or_selector`，执行一次 `reserve`、`settle`、`snapshot`、`open_round` 或 `record_access`。这是 Runtime 的预算与身份管理模式，不是独立执行技能，也不触发运行/环境预检。单次作业和多试验总预算共用原任务、步骤、尝试、配置及作业引用；保留已有 `.onescience/experiment-ledger` 记录与锁，不建立第二套余额。

## 输入与职责

通过 Primitives 召回 `experiment_ledger_contract`，继承 Task State 中批准的 protocol/budget、冻结状态、训练授权及计划试验步骤。专业方案决定投哪个问题及预算分配，资源方案提供估算，Runtime 只执行机械准入、记账和硬限制，不生成候选或科学追投判断。

| 动作 | 输入与行为 |
|---|---|
| `reserve` | 候选指纹、试验 ID、目标训练 `step_id` / `attempt`、探索/确认阶段和切分、上限与单位。请求身份属于目标训练步骤，不是当前 Runtime 记账派发身份 |
| `settle` | 原试验/尝试及正式作业记录；按实际终态和耗用结算。释放还需共享提交锁内确认从未提交 |
| `snapshot` | 项目/任务身份；返回协议、预留、耗用、剩余、失败和原作业引用，不据此自行恢复训练 |

## 执行与返回

运行 `python scripts/experiment_ledger.py <action> --workspace <project> --input <request.json> --output <new-receipt.json>`；snapshot 可省 input。脚本是预算账本唯一写入者，不手工编辑。运行提交仍使用 `job_lifecycle.py` 核验同一准入与身份；内部模块可以分开实现，不能各持一份预算。

新请求先核对授权、预算、去重和确认预留。已有在途或提交不明记录只观察原作业；终态先结算，新尝试再按原授权预留。同配置不同名字不重复运行，未知耗用不补零；已用成本超过预留也按实际记录。禁止训练时不产生训练准入；获准的推理/检查可按明确owner和execution_allowed计入同一账本，整体禁止执行时不产生任何新运行准入。

有界开发的新 Trainer 预留从 Task State 的 `research_campaign.trial_minimum_costs[step_id]` 取得已采纳的最低有效成本。缺失时返回 `missing_minimum_trial_cost`。请求上限低于该成本时返回 `below_minimum_trial_cost`，交编排器续接算力规划。准入回执绑定最低成本，提交 Slurm 前复核脚本与整分钟规则施加的实际时限。已有预留沿其原回执恢复或结算。

`reserve` / `resume_reserved` 返回可交接准入；`observe` / `await_runtime` 保留原引用并报告 partial；`reuse` 只引用旧产物；`blocked` / `plan_only` 不提交；`released` 表示确认未提交的预留释放，不是运行失败。记账动作成功为 `success`、`result_identity=not_a_result`，不代表科学成功；回执交编排器派发后续，不自行启动 Trainer。

硬限制支持本地直跑和本地或 SSH Slurm 的 `wall-seconds`，最小预留为 60 秒。Slurm 保留整分钟取整和调度器的实际耗用。本地直跑使用 GNU `timeout` 和受管进程终态回执，按实际运行秒数向上取整结算。诊断、复评及失败等成本按实际来源报告。补依赖或换技能保留原试验身份。

## 后继轮次与数据访问

open_round/record_access读取[多轮契约](research_rounds.md)，由同一脚本在原锁与父预算下办理。next_round须匹配专业方案在Task State中的绑定；新轮保留历史冻结、访问与成本，不能解冻旧轮或重置额度。回执campaign_projection由编排器写回当前状态后再派发。record_access使用工作区内、有指纹的原始样本manifest，核验声明的已用样本交集；不能自行证明未登记数据的独立性。默认有界开发的确认访问和作业派发要求有已提交且绑定当前评测决策的冻结回执。

非训练GPU诊断/推理可在reserve明确owner，仍走对应owner的真实运行与同账本结算。minimum_trial_cost来自资源规格，Runtime只核验金额和硬上限，不决定科学有效训练量。

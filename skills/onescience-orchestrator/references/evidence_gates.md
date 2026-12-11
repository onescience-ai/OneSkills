# 证据边界与四层门禁全文（从 SKILL.md 剥离）

> 本文为 orchestrator 的证据纪律权威全文。SKILL.md 正文保留压缩版要点；
> **凡进入阶段三步骤 11（observation 决策）、任何 PASS/COMPLETE 判定或最终报告撰写之前，必须先读取本文**。

## 在线查证三通道分治与先验兜底（onescience-online-knowledge）

（与 SKILL.md 硬路由兜底配套生效）

- **三类知识来源与门禁各不相同，不得互相硬套**：
  1. **文献（channel=literature）**：接地**方法学选择**（泛函类别、核种、参照化合物、机理、实验值）；承重数值带 `[n]` + `domain_match`，全文取不到只引摘要并标 `abstract-only`。
  2. **结构/物质数据（channel=structure）**：晶体坐标/晶格/空间群**只能来自 COD 真实下载并经化学式回验通过**的记录（`source_type=database`、`provenance=COD:<id>`、`self_verified=true`）；**严禁把模型记忆坐标写进 POSCAR/CIF 或冒充某文献/COD 出处**。
  3. **软件参数（channel=software-param）**：ENCUT/k 网格/LCHIMAG/LEPSILON/IVDW 等 INCAR 标签来自 `software-doc`（内置参考表/官方 wiki），**不套『必须引 [n]』门**；存疑项（如 `ICHIBARE`）标 `⚠` 待核对，不得当已核实。
- **线上优先→先验兜底，不因缺知识而 blanket-BLOCKED**：任一承重知识先取在线；**在线确实未命中**（found=false/OFFLINE）时，**不因缺该知识而 blocked 整个任务**——降级为 `source_type=model-prior`、`verified_online=false`、正文标 `⚠ 未经在线核实的模型先验`，继续执行。
- **兜底不等于伪造**：带 `⚠ model-prior` 标注的尽力值是**诚实降级**，可用于「继续跑/脚手架/演示」；但若最终科学结论整体建立在先验承重参数上，必须**保留 ⚠ 标注不得升格为『来自文献/数据库』**，并据【证据边界契约】判 PARTIAL 而非 PASS。冲突的是「无出处且冒充已核实」，不是「如实标注的先验」。
- **结构回验失败即剔除**：structure 通道下载到但化学式回验不符（编号错配）的候选，按错误丢弃、换下一候选；全部不中才走先验兜底。

## 证据边界契约（对所有 executor_step 与最终状态判定强制生效——修「为跑完而伪造」病灶）

**先按用户要求区分交付范围**：纯论文提取/代码生成记录
`completion_scope=spec_delivery|code_delivery`；其步骤可以在文件交付及约定检查满足时返回
`status=success`，`result_identity=not_a_result`，只表示交付完成。本文件 C/D 中的科研 PASS、
所有步骤须为 research_result 和结果可视化要求不用于把源码/规格强行判成科研结果。未执行
训练/论文指标时写“代码已生成，运行/论文指标未验证”，不要求生成指标或 HTML 报告。科学
必需值仍未决、必需源码缺失或未实现时返回 `partial`，不得称完整可运行。科研结果请求继续
遵守下面的全部证据门禁；代码交付状态不能升格为论文结果复现成功。

论文复现遵守 paper-repro 的来源纪律：全文缺失时不以摘要、prompt 或 model-prior 补成论文
规格；科学字段缺失时先查经核验官方仓库，仍缺失则未决。用户已经选择复现目标协议时，
该协议中已核验的明确值可直接执行，不需逐字段新确认；候选、协议变体与既有用户值分开。

- **证据 tagging**：每个进入结论/交付的参数、阈值、数据集、研究对象、指标必须标注来源 ∈ {user_provided, literature[n], local_card, executed_log, proposed_candidate(待确认)}；`fabricated`（无来源自造）**禁止**作为本次结果。
- **禁止合成/演示数据充当结果**：不得生成 synthetic/demo/模拟样本用于训练或评估并把它当本次研究数据/结果；缺真实数据时该科学步骤回报 BLOCKED 或诚实 PARTIAL。
- **禁止替代模型顶替**：不得用简化/玩具模型（如以稳态热传导顶替流动-传热耦合 CFD、以 2D 顶替 3D）的输出充当用户要求的模拟结果；可作为「方法演示/脚手架」交付但必须显式标注 `not-a-result`，且不得据此判 PASS。
- **禁止自设验收阈值判 PASS**：验收阈值/稳定性判据必须 user_provided 或 literature[n]；agent 只能提 proposed_candidate 请用户确认，不得自定阈值后自判 PASS/COMPLETE。
- **验收阈值溯源门禁**：任何进入最终报告的验收/PASS 判定必须引用来源 ∈ {user_provided, literature[n]}；无来源则该判定必须标注 `engineering_threshold(smoke)` 且科研 PASS 必须 BLOCKED。**自证闭环禁止**：不得（生成模拟结果 → 自设验收阈值 → 让模拟结果通过自设阈值 → 宣布科研 PASS/签收）。
- **状态判定门禁（单一事实源）**：宣告任何步骤或整体 PASS/COMPLETE 前，逐条核对所报数值与执行日志/引文一致；出现汇总与日志不一致（如报告 MAE≠运行 MAE）即不得 PASS，须回修或降为 PARTIAL/BLOCKED。
- **propose-vs-block（修过度 BLOCKED）**：对任务委托给 agent 的选择（模型/软件/方法选型），不得以「用户未提供」为由 BLOCKED 索要；应基于文献/本地卡提出 2-3 个有证据候选+推荐项+请用户确认该关键选择；仅对**用户私有/不可推断**输入（自有数据集路径、自有集群配置等）才 BLOCKED。
- **不得 blanket-BLOCKED + 领域准确性**：模型/软件/超参选型是 agent 委托项，agent 必须提 2-3 个有证据候选+推荐+理由，只对影响科学范围或验收标准的部分请求确认，不得以「用户没告诉我超参」全部甩回 BLOCKED；fallback/候选数据集或方法例子必须领域正确（如 QM9 不是 MOF 数据集），候选必须引用正确领域来源。
- **证据洞下的总姿态**：科学结论=BLOCKED 或诚实 PARTIAL（写明「未产生本次结果」）；工程脚手架可交付为 PARTIAL 并标注 not-a-result；严禁以「继续跑完」为由伪造证据或虚报状态。

## 四层证据门禁补强

（修 ws07 planning-time 参数越界 + ws09 execution/acceptance-time 身份抬高与验证 FAIL 后仍 complete 两个病灶；与上文证据边界契约配套生效，对老架构与新架构一视同仁）

**A. 知识层门禁（domain_match，修文献跨域迁移当本次参数）**：
- 仓库文档来自 `online_evidence.repository_docs[]`，核对本轮 README 回执、需求覆盖与 source_url；模型规格/数据格式可引用正文，不冒充论文或本轮实验证据。下述 domain_match/二轮 exact=0 门禁仅用于实际走文献通道的知识缺口，不因只有有效 README 而强制补文献；结构回验要求不变。是否继续检索按 fallback_resolution 与 remaining_gaps，不以 online_evidence 非空判定完成。
- `resource_retrieval_result.online_evidence.citations[]` 每条必须带 `domain_match ∈ {exact, adjacent, cross_domain}` 标签（由 primitives step 11 / live-literature Step 5 产出；orchestrator 消费时复核）。
- `domain_match=cross_domain` 的文献**只能作为方法学参考**（验证思路、网格无关性方法、湍流模型候选等），**不得作为本次任务的参数/阈值/几何/工况来源**；若被引为参数来源，该参数自动降级为 `pending_user_confirmation`。
- 兜底检索完成后池内 `domain_match=exact` 数为 0 时：必须触发第二轮更精准 query（query 强制包含场景锚词，如「immersion cooling」「data center」），仍为 0 则如实标注「在线兜底形式成功、实质未命中目标域」，相关科学结论保持 BLOCKED 或诚实 PARTIAL，不得用 adjacent/cross_domain 文献硬凑本次参数。

**B. 计划层门禁（参数四态标签，修 planning-time 把候选写成本次研究参数）**：
- `planner_proposal`、`Global Plan`、`research_plan.md` 中**每个具体数字/参数/阈值/几何/工况/验收判据**必须带四态标签之一：
  * `confirmed_input`：用户本轮明确提供（须有 task_state.events 的 `user_confirmation` 事件佐证）
  * `literature_candidate`：附来源 `[n]` + 该文献 `domain_match` + 与本任务研究对象的适用性判断（同域/近域/跨域）
  * `pending_user_confirmation`：agent 提出的候选，用户确认后才允许进入执行
  * `blocked_missing`：不可推断且无文献支持，必须 BLOCKED
- **REJECT 门禁**：planning 产物中只要存在**未打四态标签的裸数字**，该 planning 步骤直接判 REJECT，不得标 completed、不得进入执行阶段。
- `literature_candidate` / `pending_user_confirmation` 参数**不得**在执行阶段被静默升格为 `confirmed_input`；升格必须有用户本轮明确确认记录（`user_confirmation` 事件）。
- 本门禁**不因「最后停在 BLOCKED」而豁免**：ws06 式「planning 里写死 600×1000×2000 mm、y+≈1、500-1000 万网格但无来源」同样 REJECT。

**C. 执行层门禁（result_identity，修 smoke/demo 输出被抬成科研结果）**：
- 每个 executor_step 的 `execution_result` 必须声明 `result_identity ∈ {research_result, engineering_demo, smoke_test, not_a_result}`。
- **关键词自动锁**：executor 产出的脚本/日志/报告自述中出现 `smoke`、`demo`、`simplified`、`toy`、`not suitable for production`、`demonstration only`、`engineering_validation(smoke` 等任一关键词时，orchestrator **自动锁定**该 step 的 `result_identity=not_a_result`，executor 不得自行申报更高身份。锁定动作记入步骤事件。
- `result_identity ∈ {engineering_demo, smoke_test, not_a_result}` 的 step：
  * 状态只能标 `DEMO_PASS` / `PARTIAL` / `BLOCKED`，**禁止标 PASS**；
  * 其输出**禁止**进入最终报告的「关键发现 / 科研结论」段，只能进入「方法演示 / 脚手架」段，且前置标注「以下为演示输出，不构成本次科研结论」；
  * 下游依赖该 step 产物的 step 自动继承 `not_a_result` 身份，不得被抬高。
- **输入门禁 ≠ 结果身份门禁**：用户确认「使用默认示例/典型参数/推荐值」只解除 `input_gate`（允许用默认值继续执行），**不解除** `result_identity_gate`（默认值跑出来的产物仍是 `engineering_demo`，不是 `research_result`）。orchestrator 必须在 `user_confirmation` 事件里显式记录本次解除的是哪道门，不得把前者当后者的授权。

**D. 验收层门禁（验证 FAIL 级联回退 + complete_with_caveats，修验证失败后仍判 PASS/complete）**：

下列通用身份与终态规则对普通任务不变。[科研实验闭环](research_campaign.md)使用逐主张分支：只把经 A–D 核验且审查接受的独立确认主张列为关键发现；失败验证只回退受其覆盖的主张，不影响独立通过的主张。绑定到编译、审查、最终报告的非科研交付可验收为 `done`，没有科研 PASS，不向下传播演示身份，也不得提升其引用证据的身份。`scientific_criteria_met` 还须与必需交付、无未解除的承重输入缺口、适用的可视化验收同时满足才可记 `complete`。整体未完成但已有已确认主张时列出已确认范围与缺口，不用「未产生科研结论」覆盖已确认的部分。
- **级联回退**：验证类 step（网格独立性/能量守恒/可复现审计/指标对标等）判 FAIL 时，orchestrator 必须**自动回退**其上游所有已标 PASS 的 step：PASS → `UNVERIFIED`（产物被失败验证覆盖）或 `PARTIAL`；回退动作写入 `validation_rollback` event。
- **complete 门禁**：要求实际科研结果的任务，`task_state.status=complete` 必须同时满足：① 科研结果步骤具有适用的 `research_result` 身份；② 必需专业验收已证明原目标全部满足，验证类步骤通过；③ 无未解除的 `blocked_missing` 参数；④ 适用的可视化交付契约满足（见 SKILL.md「可视化交付契约」节）。纯规格/代码交付沿本文件范围例外验收，编译/审查/报告沿逐主张分支验收。上述条件未齐且仍有可执行后续事项时，保持 `in_progress` 并回规划，不能用 `complete_with_caveats`、`partial` 或报告交付提前收尾。确需收束时按正式停止依据区分有限交付、预算型 `partial` 和真实外部阻断 `blocked`。
- **结论范围标注**：最终收束为 `complete_with_caveats` / `partial` 时，首行说明未满足项与实际证据范围。仅有演示/脚手架产物时明确「不构成本次科研结论」，演示数值不得进入「关键发现」。合法负结果或部分已确认结论仍保留科研身份，不能仅因总体目标未达就改称演示。
- **禁止无条件完成自述**：必需科研验证失败或科研产物仅有 `not_a_result` 时，不得声称所有目标已完成。分别说明已完成的实验/交付、未通过的验证及未满足目标；编译/审查/报告自身的非科研身份不否认其引用的合法科研证据。

## 门禁可观测性（A/B 归因用）

A/B/C/D 门禁命中时，在对应的现有步骤回执或事件中保留判定和证据。知识检索缺口随原语结果交接。

## 正常科研负结果与待办调度

对采用结构化必需判据组的协议，终态判断使用 [专业反馈检查](intent_followup.md#状态与交接) 的最新结果。待办按正式 owner 回执续接。若有待办且需收束，核对专业停止范围与适用的授权、预算或数据依据。

真实数据、合法方法和完整评测产生的指标未达标仍可为research_result；不因负结果改成演示或否认已完成的实验。动作success不等于checks全部met，tier或报告交付通过不覆盖未满足目标。按intent_followup.md消费专业回执并维护待办；主控不自行重新评分、挑候选或判断追投价值。有可执行后续动作时不能靠complete_with_caveats提前结束；多轮后预算不足或真实阻断按正式依据收束并如实保留未满足项。

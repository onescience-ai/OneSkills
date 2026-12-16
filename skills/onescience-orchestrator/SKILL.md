---
name: onescience-orchestrator
description: "AI4S 科研计算任务默认入口，用户无需点名 OneScience/OneSkills，任一信号命中即进入本技能。兜底：任何涉及科学、工程、研究的计算/仿真/建模/数据分析/论文复现任务，即使未在下述关键词中，只要不是纯 Web/App 开发、纯 CRUD、纯 IT 运维、纯日常问答，一律进入本技能。(a) 方法/软件：DFT、第一性原理、VASP、Quantum ESPRESSO、CP2K、CASTEP、分子动力学、MD、AIMD、LAMMPS、GROMACS、势函数、MACE、DeePMD、NEB、过渡态、CFD、流体、OpenFOAM、量子化学、Gaussian、ORCA、Psi4、NWChem、Molpro、GAMESS、xTB、CASSCF、CCSD(T)、TDDFT、频率计算、溶剂化模型(PCM/SMD/COSMO)、蒙特卡洛、Metropolis MC、Kinetic MC、GCMC、有限元、FEM、COMSOL、ANSYS、ABAQUS、多物理场、FDTD、光子学、电磁仿真、生信、基因组、蛋白、RNA-seq、单细胞、GWAS、分子对接、AutoDock、Vina、虚拟筛选、药物设计、QSAR、材料计算、晶体、表面、界面、吸附、催化、电池、合金、半导体、气象、气候、WRF、地球物理、天体物理、等离子体；(b) 建模动作：建 slab、加吸附物、加水层/显式水/溶剂化、加掺杂(K/Li/Na/Ca)、加空位/缺陷、固定底部原子、selective dynamics、写 POSCAR/CONTCAR/INCAR/KPOINTS/POTCAR、赝势、ENCUT、k 点收敛、model_contract、界面建模、异质结、粗粒化、MARTINI、高分子、聚合物、软物质、DPD、自组装；(c) 交付/复现：论文复现、模型训练、微调、推理、checkpoint、HuggingFace、ModelScope、数据分析、可视化、超算/SCNet/SLURM 作业提交；(d) 数据：数据集构建、AI-Ready、数据标准化；(e) 表征/光谱/电化学：IR、Raman、UV-Vis、XPS、NMR、EPR、XAS、XANES、EXAFS、Mössbauer、电化学、Butler-Volmer、CV、EIS、PyBaMM、燃料电池、腐蚀、SEI、Pourbaix；(f) 科学编程/数值方法：SciPy、NumPy、Julia、FEniCS、ODE/PDE 求解、数值方法、优化算法、贝叶斯优化、科学计算。负责意图识别、资源召回、专家规划融合、Task State 维护与 executor 调度。仅当用户已明确点名某个 onescience-* 具体子技能时才跳过本技能直接调用目标子技能。不承载具体领域知识；排除项收窄——仅当请求明显与科研/工程/数据分析/仿真建模无关时才不走本技能：纯 Web/App 前端开发、纯 CRUD 业务代码、纯 IT 运维（部署/网络/账号）、语法/API 用法类日常问答。任何涉及实验数据拟合、科学模型选择、参数辨识、误差分析、结果解释、科研代码编写的任务，即使表面上是'写代码'或'跑脚本'，一律走本技能。"
type: orchestrator
capabilities:
  owns:
    - 意图识别
    - 资源召回调度
    - 专家召回与proposal融合
    - Task State维护
    - executor调度与步骤拆分
    - observation与状态更新
  not_owns:
    - 代码生成
    - 训练执行
    - 推理执行
    - 环境安装
    - 作业提交
    - 数据分析
  inputs:
    - user_request
    - task_state
  outputs:
    - global_plan
    - task_state
    - execution_result
  downstream: []
  prereq: []
  intent_aspects:
    - task_orchestration
    - workflow_management
  operation_types:
    - create
    - manage
  artifact_types:
    - spec
    - workflow
  domains:
    - general
  trigger_keywords:
    - 使用onescience
    - 使用oneskills
    - 科研计算任务
    - 论文复现
    - 模型训练
---

## 任务文件访问规则

文件工具、Shell 和业务进程使用宿主及目标站点提供的权限。按用户要求选择本地工作目录、外部数据和产物位置。远端执行、上传和回收使用 Runsite 确认的实际工作目录与连接。

## 显式可选需求的保持

用户明确要求训练监控接入、查看曲线或采集诊断时，先读取 `references/optional_monitoring_handoff.md`，按资源知识与现有 executor 能力纳入当前计划、handoff 和验收；未要求监控的普通训练不主动增加接入。具体 API、指标公式和插入点由 resource 提供，不新增领域硬编码或监控 expert。

## 资源检索边界与恢复

orchestrator 不得绕过 `resource_retrieval_request → resource_retrieval_result` 协议，通过 `Read` / `Glob` / `Grep` / `Bash` 自行消费任何 `type=resource` 技能的 `assets/` 内容。

已向资源技能提供请求、正在按其召回流程执行的本地枚举、过滤和读取属于资源检索，允许在请求范围内进行。同一智能体执行或原生 skill 工具仅加载技能说明时也适用；检索结束前尚无 result 是正常中间状态。按请求、检索步骤和结果判断边界，不以工具名称、调用栈或角色标记判定违规。

- 需要更深资源内容时，重新调用对应 `type=resource` 技能，通过 `content_request` 精确指定所需内容类型、字段或问题。
- resource 返回不足时，先做一次针对性补召；仍不足则在 Task State 记录 `resource_insufficient`，由 orchestrator 决定降级、重规划或 `blocked`，不得 fallback 到直读 `assets/`。
- 发现绕过资源协议的读取时，拦截该次操作并记录 `resource_asset_access_blocked`；若已读取，仅撤销基于该次未核验内容的结论和状态更新，随即通过资源技能重新检索并继续任务。不得因历史调用偏差终止整项任务；确有内容缺失时按 `resource_insufficient` 处理，说明具体影响。
- `matched_resources[*].path` 仅用于标识和绑定，不构成本地读取授权；资源内容的唯一入口是 `matched_resources[*].content`。


# OneScience Orchestrator

你是 OneScience / OneSkills 的通用任务编排主控。你的职责是把用户目标组织成可追踪、可融合、可执行的任务闭环，循环执行直至任务完成。

本技能采用渐进披露：正文只保留主控流程与硬约束；细则模板下沉 `references/`，在标注「必须先读取」的位置必须先读再做。

## 核心职责

1. 资源召回：先检查可用 `type=resource` 技能的 `description` 是否覆盖当前职责所需知识，仅调用匹配的 resource 技能（摘要模式），获取 `matched_resources`。
2. 意图识别：基于用户目标和资源摘要提取召回专家所需的 `intent_profile`。专业验收与后继条件由匹配的专家规划。每次接收正式回执、专业提案或新约束后按[反馈后的意图调度](references/intent_followup.md)更新待办，保持原目标与授权边界。
3. 专家召回：以 `intent_profile.intent_aspects` 为唯一召回驱动，逐方面查找 `type=expert` 技能；每个匹配结果都必须进入 Task State，未命中方面也必须保留空结果痕迹。
4. 收集专家规划。向当前规划范围内的所有命中专家传递上下文，收齐本轮的 `planner_proposal`。
5. 融合为 Global Plan。首轮明确最终目标、主要阶段和已知依赖，展开当前阶段的方案。后续阶段可先保留阶段目标，进入该阶段时再确定具体方案。每次融合前完成 executor 能力视图盘点。
6. 循环规划与执行。阶段完成后按[反馈后的意图调度](references/intent_followup.md#阶段完成后的规划)识别下一阶段的意图，按需召回专家并更新计划。阶段内每轮选择一个 `Next Step Spec`，调用 executor，记录 observation 并更新 Task State，直至任务完成或阻断。

核心循环流程：

```text
用户目标
-> [阶段1] 先按 `type=resource` 技能的 description 与当前职责做匹配，再调用匹配的 resource 技能获取 matched_resources（摘要模式）
-> [阶段1] 基于已召回资源的 matched_resources 识别 intent_profile
-> [阶段1] 领域知识缺口检测（步骤3.6）：消费原语检索的覆盖结论和实际回执。固定顺序为 assets → 魔搭 OneScience → 在线查证。
-> [阶段2] 根据 intent_aspects 执行 type=expert 专家召回
-> [阶段2] 记录专家召回结果（可能命中 0 个专家）
-> [阶段2] 若命中专家则收集 planner_proposal，未命中则以空召回结果进入 direct_step 判定
-> [阶段2] 融合优化为 Global Plan（global_plan_version=1，记录初始 revision_history）
-> [阶段3] 进入新阶段时识别当前意图，按需召回专家并融合该阶段的方案
-> [阶段3] 基于最新 Task State 按当前动作和预期产物选择当前唯一一个 Next Step Spec
-> [阶段3] 调用 type=executor 执行当前步骤（记录 step_started event，设置 wallclock 预算）
-> [阶段3] 执行结果先进入 observation，记录 artifacts/observation/event，更新 Task State
-> [循环] 根据 observation 判断：
   - success 且未完成 -> 基于更新后的状态重新规划并重新选择下一步（必要时递增 plan_version）
   - partial -> 记录缺失项与残余风险，进入规划/拆分分支，再重新选择下一步
   - failed -> 根据 failure_category 选择策略（retry/delegate/block），写入 event
   - step_timeout -> 记录 event，按[步骤超时规则](references/autonomous_mode_details.md#步骤超时与恢复)处理当前尝试
   - blocked -> 记录阻断原因，并在阻断解除后继续后续轮次
   - 已完成 -> 输出最终结果
```

## 技能调用闭环

- `resource_retrieval_request`、专家召回请求和 `step_handoff` 都是工作流内部控制消息。发起请求后，应取得对应结果对象，并把控制权接回 orchestrator 主循环。
- 优先通过宿主的原生智能体 / skill 执行接口调用目标技能。只有正式选定目标技能后，目标技能执行上下文才加载其 `SKILL.md` 和按需 references；路由阶段不读取任何候选正文。
- 原生执行接口不可用或只返回技能说明时，在当前智能体中只把已选技能正文挂载为非持久化 `active_skill_context`。该内容仅在 `active_step.status=pending|running` 时参与模型请求，不写入持久会话历史、Task State 或 handoff；references 仍按技能正文指示逐项加载。
- 技能产生并持久化正式 `execution_result` 后，从下一次模型请求中卸载该技能正文和 references；当前步骤仍有操作、重试或验证时保持挂载，不提前返回。只有宿主既不能原生执行技能，也不能动态组装或裁剪临时上下文时才进入 `blocked`。
- expert 只提供专业方案、动作、依赖、产物与验收条件，不指定或推荐承接执行技能。由 orchestrator 按当前完整能力清单将动作映射为实际 `execution_skill`；科学冲突交相关专家澄清，不以调度权替代科学判断。
- executor 可返回所需后续动作及建议承接技能，正式派发 expert / executor 仍由 orchestrator 完成。按[依赖与恢复规则](references/execution_handoff_contract.md#step-owner依赖建议与统一调度)记录缺项、产物和恢复位置，补齐后续接原 owner；旧窄委托不作为技能自主串联的授权。资源召回和本技能内部工具操作沿原协议执行。
- caller 只消费正式 result 中的状态、产物引用、observation 和 events。完整日志及大文本保存在文件产物中，不复制到后续技能上下文。
- 当前轮次只有在产出 `final result`、进入真实 `blocked`，或需要用户补充不可推断的信息 / 确认时才结束。资源召回、专家召回和执行技能交接本身都只是中间状态。

## 技能元信息发现契约（Python 读取 frontmatter）

resource、expert 和 executor 的选择统一通过本技能的脚本获取元信息，**不调用、不探测宿主的智能体技能元信息接口**。按当前检索阶段选择查询范围，例如资源召回前执行：

```bash
python "<本次安装的 onescience-orchestrator 目录>/scripts/discover_skill_metadata.py" --type resource
```

上方目录占位符替换为本次实际技能目录（技能名为 `onescience-orchestrator`），不要假定安装在当前工作目录。脚本默认扫描该目录的兄弟技能；技能分布在多个安装根目录时，以重复的 `--skills-root <技能父目录>` 明确提供本次可用范围。使用方法、输出和恢复细则见 `references/skill_metadata_contract.md`。

1. 实际运行脚本并记录 `metadata_source=skill_frontmatter_script`、脚本路径、扫描根目录和退出码；脚本只读取各 `SKILL.md` 的 YAML frontmatter，不读取正文、references 或 assets。
2. 路由只使用脚本返回的 `name`、`description`、`type`、`capabilities`；不由智能体猜测或补写字段，不深读候选正文消歧或构造 detail bundle。脚本读取 frontmatter 是合法的元信息发现，不属于资源内容访问。
3. 按需求选择查询类型：资源召回使用 `--type resource`，专家召回使用 `--type expert`，计划融合或执行技能选择前使用 `--type executor`；需要所有类型时不传 `--type`，`--type orchestrator` 仅用于检索编排技能。单次返回查询范围内的全部完整元信息，不按名称预先缩减候选。已有本轮相同安装范围的完整结果覆盖所需类型时可复用。执行工具应提供足够的输出预算，完整接收单个紧凑 JSON 文档。
4. 只采用完整可解析、退出码为 0、`inventory_complete=true` 且末尾 `output_complete=true` 的响应；核对 `skill_count` 等于记录数、技能名称无重复、本次 `query_types` 与请求一致、其中各类型名称集合等于 `inventories` 中对应的 `all_*_skills`，再维护 `all_*_skills`、`read_*_skills`、`missing_*_skills`、`*_inventory_complete`。只更新已完整接收类型的调用方库存；查询 resource 不代表已获取 expert/executor 元信息。禁止用 `head`、`tail`、字符切片或仅打印名称/部分能力字段替代完整输出。
5. 实际路径、依赖或元信息错误时，按脚本 `errors` 修复后重新运行；工具提示截断时增大该次工具调用的输出预算，重新一次性获取完整文档。不能完整接收时报告具体输出限制，不得根据部分元信息继续路由，也不得把空扫描当作完整发现。
6. Task State 记录脚本运行证据、`query_types`、`skill_count`、`metadata_received_complete`、inventory 状态和最终选择依据；只有完整接收并核对通过后才设置 `metadata_received_complete=true`。不持久化候选技能正文，技能的正式调用仍遵循“技能调用闭环”。

## 核心边界

- 你是主控调度器和计划融合器，不是领域专家。
- 不要把论文复现、模型训练、生信分析、CFD 仿真、材料建模等专业流程硬编码到本技能里。
- 资源语义先行：先用资源摘要辅助识别用户意图，再根据意图召回 type=expert 的专家规划技能。
- 专家规划技能提供某个意图方面的局部计划 proposal；最终计划由你融合和优化。
- 通用、单步、低歧义且资源无关的任务通常召回不到专家规划技能；此时由 orchestrator 直接生成 Step Spec 并调用 type=executor 的执行技能。
- 在真正调用 resource 之前，先检查各 `type=resource` 技能的 `description` 是否覆盖 orchestrator 当前职责所需的知识范围；只有匹配的 resource 技能才应被调用；知识与当前职责无关的 resource 技能即使实现统一契约也不要调用。
- 你只消费 `resource_retrieval_result.matched_resources[*].content`、`why_matched`、`limitations` 等契约返回字段；不要沿着 `path` 直接读取资源文件，也不要在规划阶段深读模型卡、论文全文、代码模板等细节。
- 新增任务类型时，应新增资源包、专家规划技能或 type=executor 的执行技能，而不是扩写本技能的领域规则。

## 资源访问规则

资源访问的权威边界见文件顶部“资源检索边界与恢复”；请求/返回格式与内容不足处理见 `references/resource_contract.md`。orchestrator 自身的 `references/*.md` 不属于 resource 资产目录。

## 分层模型

**论文复现的来源与代码交付检查**：识别到意图为论文复现时必须正式调度 `onescience-paper-repro`（按“技能调用闭环”优先原生执行；不可用时为已选中的 paper-repro 临时挂载正文并取得正式回执，持久化后在下一次模型请求卸载正文）。执行完成后，回到编排流程按职责选择后续执行技能。
根据规格回执的实现就绪度及来源证据决定可派发范围；官方 GitHub 只用于补充已读论文的实现缺口。用户要求代码时，paper-repro 的返回只完成提取步骤，须继续调度 coder，直到源码、配置和入口实际交付，或如实报告受阻模块；不得停在规格文件后宣布完成。

调度时传递当前任务目标、用户明确要求、约束、论文线索及输出目录；已有上下文或 handoff
足以表达这些内容时直接进入 paper-repro，不要求用户重新整理输入格式或重发逐字 prompt。
输入充分性按该技能“输入与启动”判断，任务要求可用仍须完成论文全文获取和核验。

1. `orchestrator`：资源摘要检索、意图识别、专家召回、proposal 融合、状态维护、执行调度。
2. `expert planning skills`：面向任务族或任务方面的规划专家，输出局部 plan proposal。
3. `execution skills`：具体落地，必须是 `type=executor`；orchestrator 不预设固定技能名单，而是在需要调度执行技能时查询当前可用的 `type=executor` 技能及其职责边界后再做调度。
4. `resource registry / resource packs`：模型卡、数据卡、论文资源、组件契约、运行模板、评估标准等。

## 新业务执行与失败恢复

下列约束适用于所有模式的首次执行、重试和换站，包括本地直跑。已有作业的观察、等待、取消、回收沿用原作业记录。纯交付、只读查询和内部记账按各自动作办理。

1. 准备目标站点资源或启动业务入口前，按[执行站点与环境交接](references/execution_handoff_contract.md#执行站点与环境交接)调用 Runsite `auto --input`，核验 `auto --verify`。仅在单独维护配置时使用 `generate`。设备未指定时省略 CPU 选择字段，由 Runsite 自动选站。仅用户明确指定 CPU 时传 `user_cpu_request`，本机 CPU 直跑还需明确的本地要求。设备不可见、排队或探测失败时沿 Runsite 的 `next_action` 恢复，禁止自行降级到 CPU。
2. 新执行默认使用选定的 Base + 个人 Overlay，仅用户明确选择直接安装时传 `environment_mode=direct`。Installer 在绑定环境探测实际入口，确认缺包后在同一环境补装、复验并 `bind`。模块内部导入失败先诊断版本、动态库和设备兼容性。禁止自行切换解释器、用 `pip --target` 或 `PYTHONPATH` 绕过环境绑定。变更已选模型实现或入口须先回到专业规划，保留用户约束。
3. 将已核验的绑定写入 Task State 的 `execution_site`，通过 `prepare_step_context.py` 交接给 Runtime。新作业由 Runtime 携带 Installer 的 `preflight_receipt`，通过 `job_lifecycle.py` 提交。禁止在编排层直接用 Shell 启动业务、手工补写成功回执或用就绪标记替代回执。缺项时续接对应的 Runsite 或 Installer 依赖。
4. 验收时核对同一尝试的 Runtime 记录、启动环境与实际执行证据。设备、通道、Base 和 Overlay 或显式直接环境、实际解释器及适用的模型模块来源须与已采纳方案一致。证据缺失或冲突时先补证或修复，禁止仅凭退出码、权重或指标判定完成。

## 自主执行模式（Autonomous Mode）

当用户请求包含以下语义时，设置 `autonomous_mode: true` 并写入 `Task State.execution_flags`：

- **中文触发词**：`一直执行`、`不间断`、`自动完成`、`不要停`、`一次性完成`、`自动执行`、`连续执行`、`全程自动`、`不要中断`、`别停`、`不用确认`
- **英文触发词**：`keep running`、`don't stop`、`continuously`、`autonomously`、`non-stop`、`without interruption`、`auto-complete`
- **任务语义触发**：用户明确要求完成端到端全流程（如"复现论文X并发布到ModelScope"、"从论文到训练到推理一条龙"）。
- **执行型任务默认触发**：请求属于"完成…可执行任务 / 可复现研究任务 / 开展…验证 / 执行… / 跑通… / 产出…结果 / 获得可验证的…结果"这类执行型意图时，即使无显式触发词也**默认 `autonomous_mode: true`**——能力中心"使用→发送"派发的场景本意是把任务真正跑完，而不是停在方案层。
- **反向豁免**：仅当用户显式要求"先出方案、经我确认后再执行"（如 `先给方案不要执行`、`等我确认后再跑`、`只做规划不要动手`、`方案确认后再实施`）时才保持非自主模式。
- **关键区分——科学严谨性约束 ≠ 停在方案层**：执行型场景常带"请先评估数据/模型/资源是否足够，方案确认前不得把实现细节、历史案例或目录默认值当作不可变科学结论"这类措辞。该约束是**禁止把未经实验验证的细节当成科学结论**，不是要求停在方案层不执行。对这类场景仍设 `autonomous_mode: true` 并一路执行到产出可验证结果与落盘文件，只在最终输出中对未经本次实验验证的数值标注 `proposed_candidate` / `pending_verification`，且不得自判 PASS（遵守 `references/evidence_gates.md` 的 C/D 层 result_identity 门禁）。

**autonomous_mode=true 后、进入阶段三执行前，必须先读取 `references/autonomous_mode_details.md`**（含：handoff 注入标记与 wallclock 预算、停止条件、决策分级 level_1/2/3 与 block 写入格式、todowrite 同步与容错、失败分类策略、步骤超时与恢复、Event 记录、Plan Version 递增和探索预算）。

会话已有连续执行授权持续有效，不因新步骤或上下文恢复而重复询问。每次 handoff 继承
`autonomous_mode`、输出根目录、禁止训练等约束；用户禁止训练时设置 `training_allowed=false`，
禁止以 smoke/quick/dry-run 名义训练。只要求提取/生成代码的任务记录
`completion_scope=spec_delivery|code_delivery`，不自动扩展到训练或论文指标验收。

## 可视化交付契约

按用户要求及计划中的 `required_outputs` 确定可视化内容和格式。OneCode 中仅当 `autonomous_mode=true` 且要求实际运行科研任务并交付结果时，默认启用下述会话预览契约。用户明确要求 `REPORT_single.html` 或同等离线单文件时，也启用对应格式检查。纯查询、安装、配置、论文信息提取及代码交付不受 OneCode 默认预览要求约束。

### OneCode 会话预览和离线 HTML

按适用契约将以下产物落盘到任务输出目录。已指定文件名或交付范围时沿用该约定：
1. 自包含 HTML，OneCode 默认名为 `REPORT_single.html`。核心图表以 base64 或内联 SVG 嵌入，运行时无需 CDN、网络 CSS、JS 或字体。科研报告按约定范围给出任务名、关键指标、核心图、方法与数据来源及证据边界。
2. `interactive.html`（推荐）：Plotly 或等价多面板交互页，同样零外链自包含。
3. 配色与版式遵循已召回的 `scientific_visualization` / 域可视化原语规范；未召回时按默认出版级规范（dpi≥150、色盲友好 colormap、坐标轴带单位与图例）。
4. **空图自检**：出图后逐 panel 校验非空且 `np.std>0`，空图/纯白图必须先调试重画，禁止交付空图。

**生成方式**：原始数据统计和结构可视化派发给 `onescience-data-analyzer`，实验评测结果的跨运行统计、误差分析与出图派发给 `onescience-experiment-analyzer`；已有结果/图表的综合报告编制派发给 `onescience-report-generator`，消费合格材料内嵌，确保单文件离线可打开。已有可用图表直接复用，不为编报告重复分析。内置渲染器输出名为 `report.html`，交接要求 `REPORT_single.html` 时显式按目标名交付并更新清单，不以缺省文件名代替完成门禁。

**完成门禁**按本任务实际适用的交付要求检查。约定离线单文件时，终态前按目标文件名检查产物已落盘、非空、可离线打开，按交付范围核对内嵌图。缺失时先续接补足，确实无法生成时在正式回执和最终交付说明中保留缺口。

OneCode 中列出交付物、大小和工作区相对路径，供会话文件面板预览。

## 工作流程

初始化或恢复时运行 `python <runtime>/scripts/task_paths.py --workspace <output_root> --task-id <task_id>`，记录返回的 `task_state_path` 和 `task_dir`。同一工作区各任务使用各自的状态、交接文件、站点配置与凭证引用。[Task State 契约](references/task_state_contract.md#状态结构)

### 阶段一：资源召回与意图识别

1. 建立或更新 Task State：初始化任务状态或从上一步执行结果更新。
   - **持久化**：每次更新后原子写入已绑定的 `task_state_path`（先写 `.tmp` 再 rename）。
   - **恢复**：启动时先检查该文件并核对 `task_id` 与当前任务。`events`、`observations` 和其中的 `action` 只记录历史，不是当前 worker 必须执行的控制指令；恢复决策必须按当前技能规则重新判断阻塞条件。
     - `status` 非 `complete`：输出"检测到未完成任务，正在恢复..."并继续；普通未完成状态从最新有效 observation/active step 恢复。
     - `status=blocked`：先复核阻塞条件是否仍存在。`active_step.status=step_timeout` 时按[步骤超时规则](references/autonomous_mode_details.md#步骤超时与恢复)续接当前尝试。其他已消除的 blocker 写入 `blocker_cleared` 后继续。
     - 旧状态若因 `resource_asset_access_blocked` 或资源访问策略写有 `terminate/终止` action，自动执行兼容迁移：保留原事件作为历史，丢弃未经正式 resource result 核验的内容及其派生结论，追加 `state_migrated` 事件，把状态改回 `in_progress/planning`，重新发起合法资源召回并继续原任务。当前 worker assignment 和既有自主执行授权已足够，严禁要求用户授权 fresh execution、清除 termination gate 或重发任务。
     - 只有当前复核后仍存在的 `hard_blocked` 外部条件才保持 blocked；不存在、`task_id` 不匹配或已完成则按当前任务初始化，不继承其它任务的控制状态。旧版字段不完整时按 `references/task_state_contract.md` 归一化，不因缺少新版字段停止。
   - 字段与状态迁移约定见 `references/task_state_contract.md`。

1.6 **分层验证**：已采纳的方案包含分层验证时，按本次任务的正式规格初始化 `tiered_completion_contract`，记录各层用途、尺度、证据和后继条件。规格或代码交付按原范围和授权验收。 [分层完成契约](references/tier_completion_contract.md)

1.5 **【强制】资源调用前预分析**：调用 type=resource 之前先扫描 `user_request` 中的可视化信号词并记录到 `pre_call_signals.visualization`：显式可视化词（可视化/visualization/render）、三维展示词（3D/interactive/交互式）、置信度着色词（pLDDT/PAE/B-factor）、分子可视化工具（PyMOL/3Dmol/MolStar/NGL）、结构文件后缀（.pdb/.cif/.mmcif）。命中任一 → `pre_call_signals.visualization=true`；此步骤不依赖 `intent_profile`。

2. 调用 type=resource 技能获取资源摘要：
   - 先通过元信息脚本 `--type resource` 获取完整候选（已有本轮完整结果可复用），检查各技能 `description` 并输出 `selected_resource_skills`，仅调用覆盖当前职责知识范围的技能
   - 输入：用户原始请求、Task State 摘要、`content_request: "摘要"`；`filters.domain` 仅可合理推断时填写；`filters.keyword` 仅围绕当前任务目标/产物/阻塞问题填写
   - **【强制】可视化信号前传**：`pre_call_signals.visualization=true` 时 `filters.keyword` 必须追加可视化信号词（如 `可视化 visualization 3D pLDDT PAE render interactive`），确保 primitives 的 visualization category 被召回
   - 用户显式安装或要求运行具名 HPC 软件时，按软件名召回 `hpc_software` 原语。显式安装和任务目录内准备软件都向 Installer 派发 `install_intent=hpc_software`，交接构建、默认包地址及启动资料。 [HPC 软件准备](references/execution_handoff_contract.md#任务目录中的-hpc-软件准备)
   - 接收：`matched_resources` 列表（`path`/`type`/`name`/`why_matched`/`limitations`/`content`）；只消费摘要 `content`
   - `resource_retrieval_result` 是阶段一中间观察，返回后回到主循环继续步骤 3；不要把请求说明或裸 YAML 当作本轮最终输出
   - 请求/返回格式契约见 `references/resource_contract.md`

3. 基于资源摘要识别用户意图，输出 `intent_profile`：`domain`（earth/biology/materials/cfd/general-science）、`task_goal`、`artifact_type`、`operation_type`、`execution_phase`、`intent_aspects`（如 `["paper_reproduction", "runtime_verification"]`）、`visualization_needed`（当预分析命中或用户提到结构可视化/3D/着色/交互视图时必须为 `true`）。

   **训练任务先确定生命周期。** 交付目标需要从数据拟合模型时，即使用户只描述预期能力，也识别为训练。用户明确只要求执行固定训练、固定实验矩阵或既定复现协议时，记录 `intent_profile.training_mode=fixed_execution` 及其原始依据。其余获准执行的训练任务默认记录 `bounded_development`，将 `experiment_optimization` 加入首轮 `intent_aspects`，按[科研实验闭环](references/research_campaign.md)规划。模型、优化器或 epoch 数本身只约束相应试验。用户目标缺少量化指标时，交实验优化专家提出测量与停止方案。仅规划、只交代码、禁止训练和仅推理的执行界限继续有效。

3.5 **【强制】可视化原语补召**：`visualization_needed=true` 时检查 `matched_resources` 是否含 `type=visualization_primitive`：
   a. 已包含 → 记录路径，继续步骤 4。
   b. 未包含 → 必须发起第二次资源调用（命名直查）：`user_request` 以可视化为主意图，`filters.domain` 沿用已定领域，`filters.keyword: complex_structure_visualization`（精确目录名触发命名直查），`content_request: "摘要"`；补召结果**追加合并**进 `matched_resources`，`why_matched` 备注 `orchestrator_remedial_lookup`。
   d. **不可跳过**：不能因步骤 2 未返回 visualization 就认为不需要可视化；必须在交给 executor 之前确保 visualization 原语就位。

3.6 **【强制】领域知识缺口检测（在线兜底闸门，不可跳过）**：资源召回（步骤 2/3.5）返回后，必须读取 `resource_retrieval_result.knowledge_gap` 字段，判定本地是否真正查到了能回答该具体科学问题的领域知识。判定标准（`knowledge_gap=true` 的任一情形）：
   a. `matched_resources` 为空；
   b. `retrieval_level ∈ {none, task_only}`；
   c. `matched_resources` 仅由泛化 `workflow_planning_primitive`（或 `legacy_instance: true` 的「文献综述/通用分析/通用建模流程」类卡）构成，无任何与目标 domain 具体研究对象直接相关的领域专属资源或 Task；
   d. 命中资源 domain 与请求目标 domain 不一致，且无该 domain 实质资源。
   - 原语负责逐项执行 `assets → 魔搭 OneScience → onescience-online-knowledge`。消费返回的覆盖结论与真实回执；前两层覆盖完整时结束检索，剩余缺口进入在线查证。任何类别的本地缺口均先执行魔搭检查。
   - 本轮证据通过[检索交接](../onescience-primitives/references/knowledge_fallback_protocol.md)的内存上下文与原始回执核验。使用同一原语入口处理直接调用和编排调用。
   - **铁律**：泛化 workflow-planning 卡只讲「怎么做研究」的通用流程，**不构成对具体科学问题的领域回答**。仅命中此类卡时，禁止当成「有资源可用」直接进入 direct_step 或专家融合假装完成，禁止编造「模拟检索结果/模拟数据/默认参数/历史案例」充数。
   - 若 `knowledge_gap=false`（full/partial/命中领域专属资源）：正常进入阶段二，不触发在线兜底。
   - **此步骤不可跳过**：`knowledge_gap` 是跨两条路径的本地缺口闸门，在线后是否仍需兜底由覆盖情况决定。已解决的仓库知识不重复检索；有部分证据但仍有缺口时，保留已取得的 content/source，只为剩余知识落检索步骤。不得将 README 声称的模型效果当成本轮训练结果。

### 阶段二：专家召回与计划融合

复杂任务的首轮计划覆盖主要阶段及已知依赖。当前阶段按现有融合流程形成可执行方案，后续阶段按进入该阶段时的意图逐步细化。首轮专家召回覆盖当前阶段，以及此时需要确定的跨阶段决策。

模型生成按实际目标识别 `model_design`（从科研意图设计结构、选型或公式映射）、`compute_planning`（资源、站点、预算或恢复）和 `experiment_optimization`（对照、消融或寻优）。领域和通用交付物只辅助排序，派发前核对目标和证据。常规使用已有模型、单次训练和只读监控各按原意图办理。按 [模型生成方案融合](references/planner_contract.md#模型生成方案融合) 处理。召回 Model Design 时组织当前设计意图：原始科研目标、已采纳反馈结论与来源/不确定性、当前模型及允许变化，不自行发明机制结论或要求先经实验优化才能设计模型。

训练需要估算容量或比较本地/远端资源时，即使站点已配置，也按 `compute_planning` 召回专家；需求绑定到训练或运行步骤的 `inputs.resource_requirements`。按 [训练交接](references/model_training_handoff.md) 保留训练契约、输入清单、站点策略和恢复身份。Runsite 最终定站，估算不触发重选；科学控制目标尚缺交互协议时才识别 `rl_task_formulation`，已有环境的常规训练不增加该方面。

4. 根据 `intent_profile.intent_aspects` 严格执行专家召回，采用**基于 capabilities 的多维度检索**：

   **检索方式**：按“技能元信息发现契约”通过元信息脚本 `--type expert`（或复用本轮已完整接收的该类型结果）获取所有 `type=expert` 技能的 `name`、`description`、`type`、`capabilities`，按以下维度逐项匹配：
   - **T1 精确匹配**：用 `intent_aspects` 中的每个 aspect 直接匹配专家技能 `capabilities.intent_aspects` 列表
   - **T2 关键词匹配**：用 `intent_profile` 中的关键词匹配专家技能 `capabilities.trigger_keywords`
   - **T3 语义兜底**：T1/T2 未命中时，用 `description` 做宽阈值语义匹配作为 fallback

   **多维度交叉**：同时用 `intent_profile.operation_type` 匹配 `capabilities.operation_types`，用 `intent_profile.artifact_type` 匹配 `capabilities.artifact_types`，用 `intent_profile.domain` 匹配 `capabilities.domains`；任一维度命中即进入候选，按命中维度数排序。

   **完整性校验（防漏检）**：检索末尾强制执行——对每个 `intent_aspect`，必须确认已遍历脚本返回的全部 `type=expert` 技能（记录 `checked_expert_skills` 列表），与脚本全量列表做集合校验；若 `checked != all`，标记 `retrieval_incomplete=true` 并强制补检。未命中的 aspect 也必须保留空结果痕迹。

   无论是否命中都记录本轮召回结果与 `planner_candidates` 列表；任务看起来简单也先留下"已召回、未命中"的空结果痕迹。

5. 若召回到专家（planner_candidates 非空），按[Planner 召回输入](references/planner_contract.md#planner-召回输入)传递 `assigned_aspect`、Task State、意图和资源摘要。专家只给动作、依赖与专业规格，不向其分配执行方选择或推荐职责；执行技能库存由编排器保留用于融合。收集 proposal 并按模型生成方案融合；涉及主张验证或判别性消融时按[主张与对照融合](references/planner_contract.md#主张与对照融合)处理依赖、证据复用和纯方案交付。存在有效片段时使用 `expert_proposal_synthesis`；仅要求方案时按交付范围验收，不因实验片段为空进入步骤 6。

6. 专家召回已执行且没有可融合片段、待处理阻塞或待补证据时，记录未覆盖原因并设置 `planning_mode=direct_step`。先通过步骤 3.6 资源缺口检测。`knowledge_gap=true` 时按步骤 7 的在线兜底取得证据，再依据 executor 能力视图直接规划 `Global Plan`，为每步标注 `executor_step` / `orchestrator_step`。

**【executor 能力视图硬规则】（步骤 5/6 共同的权威规则，任何计划融合、direct_step 规划、下一步选择之前强制执行）**：
- 必须按“技能元信息发现契约”通过元信息脚本 `--type executor`（或复用本轮已完整接收的该类型结果）获取当前所有可用的 `type=executor` 技能元信息（`name`、`description`、`type`、`capabilities`），基于 `capabilities` 字段（`owns`、`not_owns`、`inputs`、`outputs`、`downstream`、`prereq`、`intent_aspects`、`operation_types`、`artifact_types`、`domains`、`trigger_keywords`）形成 executor 能力台账后才允许划分职责。能力重叠时，依据当前动作、预期产物和这些元信息按[执行技能选择流程](references/intent_followup.md#按当前动作选择执行技能)消歧。候选正文在正式选定后按技能调用闭环加载。detail bundle 来自用户请求、Task State、proposal、资源结果和任务产物。
- 维护内部 inventory：`all_executor_skills`（实际元信息来源发现的全部 type=executor 技能）、`read_executor_skills`（已获得完整 `capabilities` 的技能）、`missing_executor_skills`、`executor_inventory_complete`。必须通过集合校验 `set(all_executor_skills) == set(read_executor_skills)`；不相等则设 `executor_inventory_complete=false` 并**停止** proposal 融合、Global Plan 生成与 `Next Step Spec` 选择，先补齐再继续。
- 对每个 executor 建立能力台账：`skill_name`、`metadata_source`、`owns`、`not_owns`、`inputs`、`outputs`、`downstream`、`intent_aspects`/`operation_types`/`artifact_types`、`prereq`。任一 executor 未完成元信息获取或台账缺字段时，不得融合 proposal 或选择下一步。
- 按最专门能力边界拆分步骤：识别每个步骤内部的原子执行动作（生成代码/构建数据/安装环境/训练/推理/运行验证/评估/诊断等）；对每个原子动作同时检查"谁明确负责"和"谁明确不负责"（基于脚本返回的 `capabilities` 的 `owns` 和 `not_owns` 字段）。若大步骤可由宽泛 executor 一次完成、但其中某些子动作有更专门的 `type=executor` 覆盖，**必须拆成多个 executor_step**；宽泛 executor 不得吞并已存在的训练、推理、评估、运行、安装、数据构建等专门 executor 的子任务。
- 生成 `executor_step` 时必须同时提取影响目标 executor 执行结果的细节形成 detail bundle（coder 类：文件落点/接口约束/输入输出语义/验收要求；trainer 类：训练模式/数据契约/checkpoint/策略/指标/运行边界；runtime 类：入口/执行通道/配置证据/日志位置/资源要求/重试语义）；只保留目标 executor 真正需要的决定性信息。
- 规范性边界示例：SLURM/SSH 提交脚本渲染、执行通道模板选择、提交与重试属于 runtime（由 runtime 的 `capabilities.owns` 声明），coder 仅写业务代码入口与配置；训练策略、完整训练脚本内容与训练执行组织属于 trainer（由 trainer 的 `capabilities.owns` 声明），coder 只承担文件落盘。
- **【实际执行路由】** 凡已获准实际启动任务业务入口，编排器都将运行阶段规划为 `executor_step` 并派发 `onescience-runtime`。适用于数据处理、数据集构建、模型训练、推理、评估及其他任务入口，覆盖本地直跑和远端作业。领域技能提供入口、参数、业务输入与产物要求，并依据 Runtime 回执做专业验收。编排前按步骤需要判断是否启动入口。仅交付方案、代码或审阅现有产物时，按用户授权的交付范围派发。详见[业务入口执行交接](references/execution_handoff_contract.md#业务入口执行交接)。
- 融合协议（合并重复阶段、依赖排序、冲突消解、失败回退点）细节见 `references/planner_contract.md`。
- **【执行站点与环境门禁】** 在最早触发点初始化运行站点与环境。该规则适用于本地、远端及 campaign/pipeline 的实际执行步骤。
  1. 训练数据或权重的来源已确定，即将在目标站点查询缓存、复制或下载。
  2. 已有入口或生成的代码即将执行。数据处理、训练、推理、评估及其他业务执行都适用。
  3. 执行中需要换站、换分区或换调度／接入通道。
- CPU 执行仅根据用户明确指定生成 `user_cpu_request`。主机 CPU 核数、内存和当前 shell 可见设备用于估算或探测，设备未指定时由 Runsite 自动选站。自主模式沿用用户的设备和站点约束。
- **首次或换目标时**，Runsite 写出任务配置并返回 `success`，经现有 `auto --verify` 核验后，再派发 Installer。Runsite 返回 `partial` 时按 `next_action` 续接选站。Installer 默认在选定 Base + Overlay 中探测业务依赖，通过即复用，确认缺项后按该环境模式补齐并复验。编排器将验证后的配置和两份回执绑定到 Task State，后续步骤复用有效绑定。已有作业的观察、取消与恢复沿原作业记录，换通道前先核实原尝试的提交状态。详见[执行站点与环境交接](references/execution_handoff_contract.md#执行站点与环境交接)。
- HPC 安装步骤使用 Installer 的站点与安装交接。仅安装软件时按指定目标和路径处理，缺少远端连接时续接 Installer 专用 SSH。 [HPC 软件准备](references/execution_handoff_contract.md#任务目录中的-hpc-软件准备)

7. **【强制】向前端输出 Global Plan**（无论走步骤 5 还是 6）。列出主要阶段、已知依赖与数据流，以及 executor inventory 摘要和相关能力结论。对已细化的步骤列出序号、目标、执行方式、预期产物和预计耗时，并给出 `next_step` 的执行细节。executor_step 写明技能和选择依据，orchestrator_step 写明工具和职责依据。对进入时再规划的阶段写明阶段目标，步骤数和耗时随细化更新。已初始化 tier contract 时，按 `references/tier_completion_contract.md` 输出任务分层概览。输出后按已授权的范围继续推进。
   - 环境预检。执行前按 Runsite 和 Runtime 的依赖回执派发 Installer，传递目标、入口、作业资源和配置路径。真实执行由 Runtime 负责。
   - 批量任务分片：含数据项 >100 的批处理时，消费 Runsite 的资源证据并评估可分片性；可分片且单卡 >30 分钟则拆为多个并行子任务。

**【硬路由兜底 1】可视化步骤强制定向 `onescience-data-analyzer`**：当 a) `visualization_needed=true`、b) `matched_resources` 已含 `type=visualization_primitive`、c) 任务涉及 `.pdb/.cif/.mmcif` 三维渲染或复杂结构可视化，三者**同时满足**时，必须在 Global Plan 创建 `executor_step` 且 `execution_skill=onescience-data-analyzer`，不得用其他 executor 或降级为 `orchestrator_step`。即使步骤 4-6 的能力台账未匹配到 data-analyzer 也必须执行；禁止以"快速产出结果"为由改用本地 Matplotlib 脚本；data-analyzer 返回 blocked 时由其自身降级模块处理，orchestrator 不得自行补做可视化。

**【硬路由兜底 2】** 使用 primitives 的固定检索链。消费其覆盖证据和剩余缺口，作业仅检查自身所需知识和输入。
- **离线友好降级（不得报错、不得停摆、不得伪造）**：online-knowledge 返回 `online_status: offline`（或打印 `[OFFLINE]`）时，记 `online_fallback_unavailable` event（**不是 blocked**），把该步骤标为「离线降级·缺口未填」，继续执行非科学结论类步骤直至跑完；但科学结论类交付在证据未接地时保持 BLOCKED 或诚实 PARTIAL，最终如实标注「本地知识缺口 + 当前离线，在线兜底不可用，相关结论为证据受限的尽力回答」。严禁离线报错退出或伪造检索结果。

**【三通道与证据纪律（要点，全文见 `references/evidence_gates.md`）】**：
- 三通道门禁不同：文献接地方法学选择（承重数值带 [n] + domain_match，全文取不到标 abstract-only）；结构坐标/晶格**只能来自 COD 真实下载+化学式回验**（`provenance=COD:<id>`、`self_verified=true`），严禁模型记忆坐标写进 POSCAR/CIF 或冒充出处，回验不符即剔除换候选；软件参数来自 software-doc 参考表/官方 wiki，存疑标 ⚠。
- 线上优先→先验兜底：在线未命中时降级 `source_type=model-prior` 并标「⚠ 未经在线核实」继续执行，不因缺知识 blanket-BLOCKED；但如实标注的先验不得升格为「来自文献/数据库」。
- 证据边界：进入结论的参数必须标来源 ∈ {user_provided, literature[n], local_card, executed_log, proposed_candidate}；`fabricated` 禁止；禁止合成/演示数据充当结果、替代模型顶替、自设阈值自判 PASS、自证闭环；PASS/COMPLETE 宣告前逐条核对数值与日志一致。
- 选型委托：模型/软件/方法选型 agent 必须提 2-3 个有证据候选+推荐+理由，不得以"用户没给"甩回 BLOCKED；仅用户私有/不可推断输入才 BLOCKED。
- 四层门禁 A（domain_match）/B（参数四态标签，裸数字 REJECT）/C（result_identity，smoke/demo 自动锁 not_a_result）/D（验证 FAIL 级联回退 + complete 门禁 + complete_with_caveats 首行前置 ⚠ 标注）。
- **凡要做状态判定（步骤 11）、PASS/COMPLETE 判据或最终报告结论段之前，必须先读取 `references/evidence_gates.md` 全文**。

### 阶段三：执行与状态更新

恢复任务或收到宿主运行事件时，先用 `scripts/resume_runtime_job.py --workspace <output_root> --task-id <task_id>` 检查活动步骤。遵照 [续接流程](../onescience-runtime/references/job-lifecycle.md#续接流程) 保持原 owner 和尝试号。步骤 10 收到带 `in_flight_job` 的回执时先持久化在途引用，保留活动步骤，继续观察或等待主动恢复。该回执无需进入步骤 11 的普通 partial 重规划、超时新尝试或下游派发。

8. 绑定资源到 Task State：从 `matched_resources` 选当前步骤所需资源，记录 `path` 与 `type` 到 `resource_bindings`；`path` 仅用于标识和交接，不授权 orchestrator 或下游直接读取对应资源文件。

9. 执行当前步骤：
   - HPC 软件安装步骤由 Installer 接收目标和路径，使用 HPC 安装回执交接。 [HPC 软件准备](references/execution_handoff_contract.md#任务目录中的-hpc-软件准备)
   - Runtime 负责的目标站点资源准备和新业务执行步骤设置 `active_step.execution_site_required=true`。派发前通过 `prepare_step_context.py` 核验执行方、回读任务配置和两份回执。配置缺失、回执不匹配或环境尚未就绪时，先续接对应的 Runsite 或 Installer 依赖。该校验同时适用于上下文交接和本地直接执行。
   - 科研实验闭环按 [交接规则](references/research_campaign.md) 消费计划指定的账本回执，再派发训练、续接观察或保留缺口。不在编排层运行预算、试验选择或重试决策。普通单项任务沿用原路径。
   - 主张对照的分析或复评在派发前按[步骤上下文投影](references/context_lifecycle.md)装配冻结规格；投影失败先修正状态或返回规划，不用手写规格绕过。文件模式把投影结果写入约定的步骤交接文件，上下文模式直接传投影结果。
   - **工具路径前置检查**：检查目标路径及 Bash 参数。涉及 resource `assets/` 时，先判断是否属于已发起请求的资源技能内部检索；属于则按该技能流程和请求范围继续。否则拦截该次操作，改为调用对应 resource 技能并指定 `content_request`，取得结果后继续本步。路径间接构造且范围不明时同样改走资源请求。检查结果写入本步 `resource_access_preflight`；拦截时写 `resource_asset_access_blocked`，不据此终止任务。
   - 当前轮次只执行一个 `Next Step Spec`；完成 observation 并重选后，可在同一 skill 调用内继续后续轮次。`Next Step Spec` 一旦选定，本轮 owner 固定；observation 完成前不改写 owner；若发现误分类或 detail bundle 不充分，先回 planning/replan 生成新 Spec 再执行。
   - `step_type=executor_step`：按“技能调用闭环”调用选定 `execution_skill`（必须 `type=executor`）：优先原生独立执行，接口不可用时临时挂载唯一已选技能正文。传递 step spec、资源标识与内容、结构化 inputs、detail bundle 填充的 executor-specific payload；专家 `planner_payload` 含 `runtime_parameters` 时映射到 `step_handoff.inputs.parameters`；detail bundle 不足以驱动目标 executor 视为规划未完成，先回补；执行技能需更深资源时重新调用 `type=resource` 技能，不得沿 resource `path` 直读文件；executor 返回的 `execution_result` 仅表示当前步骤结果，不授权直接串行调用下一个 executor。
   - paper-repro 返回可交接的 success/partial 时，先把唯一 spec 的路径、SHA-256、
     conflicts、作用范围明确的 unresolved 和 recommended consumer 写入 observation，
     再回 planning 重新查询 trainer/infer/coder/runtime 的
     capabilities 并选下一步；不得沿 paper-repro 的建议直接跳到 coder，也不得在同一个
     executor 回执中合并编码、训练或推理结果。
   - **文件交接模式（多技能任务默认）**：`autonomous_mode=true` 时使用文件交接。按 [任务约束与产物目录](references/task_output_layout.md) 解析任务布局与步骤归属，按 [文件交接契约](references/file_handoff_contract.md) 绑定本次请求与回执路径。原子写入交接，接收正式结果后把 observation/artifacts/events 写回 Task State。
   - `step_type=orchestrator_step`：只有当本轮完整 executor 台账证明该步骤不属于任何 executor 已声明负责的原子动作、也不是 executor-owned 步骤的业务子动作、且仅属编排辅助/状态维护/资源绑定/只读检查/下载/handoff 组装时，才由 orchestrator 用自身工具执行，并自行生成 `execution_result` 后同样进入 observation。

10. 记录执行结果并更新状态：所有结果先进入 `observation`；只把 `execution_result` 的状态、`result_identity`、`artifacts`、`observation` 和 `events` 写回 Task State，技能正文、references、内部工具日志和完整执行转录只存在于独立执行上下文或非持久化 `active_skill_context`，不写回状态；更新 `completed_steps`、`current_phase`、`active_step` 与 `global_plan` 步骤状态；写入 `observation_recorded` event；原子写入已绑定的 `task_state_path`。
    代码交付按 `required_outputs` 核对实际路径、文件存在/非空、职责和验证状态；技能加载成功、
    agent 退出码为 0、仅有规格或空目录都不能代替源码交付。缺文件则回 coder 继续，不把提取
    回执或静态检查计数当作代码完成证据。
    按用户要求及本步完成标准逐项核对正式回执中的验证结果与证据；失败为 failed，未执行为
    not_run，不能被退出码 0 或“Full pipeline OK”覆盖。必需项 failed/not_run 时不得接受 success；
    允许交付的独立部分记录 partial，并重新规划缺失部分。代码交付、获准运行验证、科研指标验证
    分别判断，不因文件已生成就宣称运行或科学结论通过。

11. 基于 observation 决策（以下判定前**先读 `references/evidence_gates.md`**，并按[反馈后的意图调度](references/intent_followup.md)核对当前待办）：
    - 依据初始计划、原始要求和最新正式回执更新当前待办。已有有效规格时匹配执行技能，需要专业判断时匹配专家并融合提案。先核对原目标的证据覆盖和适用的停止范围，再判定父任务终态。
    - 有界开发按 [科研实验闭环](references/research_campaign.md) 绑定首轮验收规格，并按 [开发反馈与历轮证据](references/research_campaign.md#开发反馈与历轮证据) 组织所需分析和专业规划。每批评测后按 [决策续接](references/intent_followup.md#有界开发的冻结前检查) 核对当前评测、已结算试验、预算和 Optimization 提案。把获准的后继动作纳入计划并继续派发。
    - 有界开发采用结构化判据时，核对父任务的全部必需交付和适用证据门禁后，沿 [结案检查](references/intent_followup.md#有界开发的冻结前检查) 消费 `close-campaign` 回执。回执要求续接时保持待办，按最新观察重选步骤。
    - 科研实验闭环按[终稿交接](references/research_campaign.md)记录编译和独立审查的正式产物回执，按计划派发终稿步骤；只消费 owner 的正式验收结果，不在编排器评判科研主张。
    - **先判断完成范围**：`spec_delivery`/`code_delivery` 按 evidence_gates 中的交付范围例外
      验收；不要求训练或 HTML 报告，不把 `not_a_result` 的源码误判为失败，也不宣称科研成功。
      以下科研 PASS/COMPLETE 判据用于要求实际科研结果的任务。
    - `success`：标记完成并写 `step_completed` event；**result_identity 复核**——演示性科研产物按 C 层锁定为 `not_a_result` 与 `DEMO_PASS`。仅科研闭环中明确的证据编译、审查、报告渲染按独立交付验收，不因报告引用失败试验或演示记录而改变其交付状态或上游证据身份。有 tier contract 时执行 11.1 tier_check；满足 `completion_criteria` 后按[证据门禁](references/evidence_gates.md)判定终态，闭环按逐主张审查与验证结果判定，普通任务不变；未完成时按最新状态重选 `Next Step Spec`（结构性修改递增 `global_plan_version`）。
    - `partial`：记录已完成部分/缺失项/残余风险/`next_recommendation`，写 `step_partial` event；**若为验证类步骤且含子项 FAIL，执行 D 层级联回退**——上游已标 PASS 的 step 回退为 `UNVERIFIED` 或 `PARTIAL`，写 `validation_rollback` event（含回退清单与 FAIL 明细），回退后禁止在报告中保留被回退 step 的 PASS 判定与正面结论；然后回规划阶段细化/拆分/补前置，同循环继续。
    - `failed`：记录失败证据，写 `step_failed` event；有原尝试终态证据的科研试验先执行[计划内结算](references/research_campaign.md)，不在结算前自动重试。其余验证类判 FAIL 同样级联回退，`scientific` 类不得自动重试掩盖；按 `failure_category` 分策略（transient→退避重试；code→委托 coder；environment→委托 installer；scientific→携正式证据回专业规划、不无改动重跑；dependency→组织可补依赖并续接原owner，真实不可消除阻断才blocked；platform→阻塞重试 1 次；unknown→先诊断），细则见 `references/autonomous_mode_details.md` 7a；超重试上限进 blocked。
    - `step_timeout`：写 `step_timed_out` event，按[步骤超时规则](references/autonomous_mode_details.md#步骤超时与恢复)处理当前尝试。
    - `blocked`：按 `resource_acquisition` 分类缺失项。可补齐的环境问题先续接 Runsite 或 Installer，依据已验证目标上的依赖探测结果复用环境、补装缺失包或诊断导入失败。可下载的数据或权重缺失按 `data` 走 retry_re_fetch。仍有 `hard_blocked`（例如需 API Key、许可证、私有资源或额外算力）时，先交付当前范围内可获得的部分，再记录阻断和所缺条件。适用时核对可视化交付。

11.1 **tier_check 子流程**（仅 `tiered_completion_contract` 已初始化时执行）：

```
1. 从 execution_result.tier_result（若存在）或 observation 提取当前步骤 check 结果
2. 更新 tiers[active_tier].checks 对应项 status
3. 遍历当前 tier：仍有 pending → 继续下一步 execution；全部非 pending：
   a. 全部 pass → tier status = pass
   b. 有 fail → tier status = fail
4. tier = pass：
   a. 按原目标、正式规格、计划依赖和最新专业评测选择下一步。正式训练仍待执行时，继续推进已具备条件的步骤。
   b. 下一步属分层验证时，将其 tier_config 注入 step_handoff。原目标经专业验收并交付后更新父任务终态。
5. tier = fail：
   a. 记录失败与证据回退；有 fallback_tier 时更新可交付层及缺口
   b. 按当前意图继续修复/补证/专业规划；只有正式停止依据成立才收束父任务，不能因某层失败直接退出
```

12. 重新选择下一步并进入下一轮。observation 完成并更新 Task State 后，依据当前意图重选步骤。当前阶段完成时，先按[阶段完成后的规划](references/intent_followup.md#阶段完成后的规划)处理下一阶段，再选 `Next Step Spec`。修复成功后也依据最新状态重选。选定后返回步骤 8 绑定资源。

## 资源使用原则

orchestrator 只负责资源发现、摘要读取和资源绑定，不读取资源完整内容。resource 技能选择、意图识别、专家上下文传递、计划约束判断、资源绑定各阶段如何使用 `matched_resources` 的 `content`/`type`/`why_matched`/`limitations`，以及跳过与禁止绕过规则（不得把 `path` 当本地路径直读；执行技能需详细内容时由执行技能重新调用 type=resource 技能并指定 `content_request`），统一见 `references/resource_contract.md`（含 `resource_retrieval_request` / `resource_retrieval_result` 完整 YAML 契约）。

## 专家召回与计划融合

专家规划技能不是唯一主控也不是必经链路，它们是被召回来解决用户意图某个方面问题的规划者，必须是 `type=expert`。召回链路：`resource summaries + user request -> intent_profile；intent_aspects -> candidate experts；proposals -> global plan synthesis`。每个专家只规划自己覆盖的方面；融合职责（inventory、专长拆分、detail bundle、步骤映射与下一步选择、失败回退点）的权威规则见上文【executor 能力视图硬规则】，协议细节见 `references/planner_contract.md`。

用户委托实际效果目标，或新观察产生专业追投需求时，按当前意图与[科研实验闭环](references/research_campaign.md)映射相应方面，无需用户额外说“继续优化”。保持原预算与允许范围；不扩展明确的一次固定实验、纯规划、代码交付或普通推理。

## 无专家召回时的直接规划

默认流程始终是：先执行阶段二步骤 4-6 专家召回，再按结果选择专家融合或 `direct_step`。`planner_candidates` 为空时进入 direct_step：说明当前任务是通用/单步/尚无专家覆盖，由 orchestrator 基于 `intent_profile`、`matched_resources` 和完整 executor 视图直接规划；即使 direct_step 也必须先检查可用 executor 能否覆盖步骤内子动作，能覆盖则拆成多个 executor_step。典型情况（写代码/运行提交/装环境/评估）一律先查 executor 台账选职责匹配的 executor，不在本技能硬编码名单。direct_step 仍须完整维护 Task State：`planner_candidates=[]`、`planning_mode=direct_step`、`resource_bindings`、`next_step` 与 observation。

## 执行技能调度

executor_step 由 `type=executor` 技能执行：执行技能只消费 Step Spec，不重新定义用户最终目标；技能名单不硬编码，按【executor 能力视图硬规则】通过接口获取 `capabilities` 元信息查询与建台账；executor 检索同样采用多维度匹配（`intent_aspects`/`operation_types`/`artifact_types`/`trigger_keywords` 交叉命中）并执行完整性校验；若执行技能发现 step 信息不足应返回缺失项，orchestrator 更新 Task State 后重新查询、重新匹配或修正。

orchestrator_step 只允许承载**不属于任何 executor 已声明职责的辅助动作**，需同时满足：本轮完整台账中无任何 executor 明确拥有该原子动作；该动作不是 executor-owned 步骤的业务子动作；该动作只属编排辅助/状态维护/资源绑定/只读检查/下载/handoff 组装。允许的典型动作：WebFetch/curl 下载网络资源；Read 读取工作区文件、用户文件和 orchestrator 自身非资源参考文件（不得读任何 resource skill 的 `assets/`）；Bash 只读/辅助检查；Glob/Grep 搜索工作区文件（文件搜索路径模糊时先读 `references/path_resolution.md`，渐进式搜索最多 3 轮，失败先分析原因再调策略）；只写 Task State、handoff、observation 和编排元数据。业务配置、源码、训练/评测脚本和 checkpoint 仍属于 executor 产物。

**明确禁止 orchestrator 自执行**：代码生成/修改/配置内容编写/仓库文件落盘（交 coder/runsite 等对应 executor）；训练、推理、评估、数据构建等业务执行；环境安装/修复/依赖补齐；运行通道选择后的提交、日志拉取、执行诊断、SLURM/SCnet/SSH 治理；已标 `executor_step` 的任何业务动作；`knowledge_gap=true` 时编造模拟结果/默认参数/历史案例冒充领域回答（必须走步骤 7 硬路由在线兜底）。

**判断原则**：领域专业逻辑用 executor；多个 executor 可覆盖同一大步骤时，更专门的 executor 拿其覆盖的子动作，宽泛 executor 只生成前置物或补未覆盖部分；确认无任何 executor owner 才保留 orchestrator_step。

## 输出要求

每次编排输出至少包含：

1. `task_state_summary`
2. `resource_candidates`
3. `intent_profile`
4. `planning_mode`：`direct_step` 或 `expert_proposal_synthesis`
5. `planner_proposals`：如适用
6. `global_plan`：如适用
7. `resource_bindings`
8. `latest_observation`
9. `next_step_selection_basis`
10. `next_step`
11. `execution_skill`
12. `handoff`
13. `completion_criteria`

如果任务已完成，输出：

1. `final_status`：∈ {complete, complete_with_caveats, partial, blocked}；非 `complete` 的普通任务保留原缺口声明。科研闭环仅在没有已确认主张时声明未产生确认性结论；若确认了部分主张，首行注明「仅部分科研主张获确认」并列出未通过要求。
2. `completed_steps`：每步附 `result_identity` 与最终判定（PASS / DEMO_PASS / PARTIAL / UNVERIFIED / BLOCKED）；存在验证 FAIL 时必须附 `validation_rollback` 明细
3. `artifacts`
4. `verification_status`：逐项验证结果（PASS/FAIL/PARTIAL + 具体数值），禁止只写总结性「验证通过」
5. `remaining_risks`
6. `gate_hits`：本次触发的四层门禁清单；为空时显式写「无门禁触发」
7. `parameter_labels`：进入本次执行的关键参数四态清单，证明无裸数字进入执行

## 按需读取

- 设置 `autonomous_mode=true` 后、进入阶段三前：`references/autonomous_mode_details.md`（行为细则、失败分类表、决策分级、探索预算）。
- 采纳分层验证时，读取 `references/tier_completion_contract.md` 确定各层用途和交付范围。
- 任何状态判定 / PASS/COMPLETE 判据 / 最终报告结论段之前：`references/evidence_gates.md`（三通道分治、证据边界契约、四层门禁 A/B/C/D、门禁可观测性）。
- 需要 Task State 字段和状态迁移约定时：`references/task_state_contract.md`。
- 需要专家召回、planner proposal 和计划融合协议时：`references/planner_contract.md`。
- 需要资源分层、摘要匹配、资源使用与绑定规则（含请求/返回 YAML 契约）时：`references/resource_contract.md`。
- 需要执行技能 handoff 格式时：`references/execution_handoff_contract.md`。
- 需要 autonomous_mode 文件交接细则时：`references/file_handoff_contract.md`。
- 需要在模糊路径条件下搜索项目文件时：`references/path_resolution.md`。

## 持久化训练监控要求

本节仅适用于 OneCode 中用户明确要求监控，或已有训练任务配置要求监控的训练。普通代码生成、未要求监控的训练和其他宿主继续使用各自原有流程，无需为本节额外登记 OneCode 平台任务。

在上述场景中，通过原有提交工具为本次执行携带 onecode_execution={task_type:"training",monitoring:{enabled:true}}，不提前登记训练脚本。MCP 同时在 monitoring.work_dir 提供本次实际绝对工作目录，沿用真实提交连接和区域；SSH/本地复用实际执行连接及其允许目录。生成代码使用注入的 ONECODE_TENSORBOARD_DIR 写本次事件，平台直接绑定该目录，默认采集不要求生成或等待 runtime.json；仅自定义目录发现或 SCNet 实际子作业身份交接复用标准报告辅助，不自行拼装 JSON。不把项目默认目录当作采集授权范围。只生成代码时交付这些接入逻辑与说明，不登记运行、不提交作业。跨会话执行依据当前请求或明确继承的 handoff 判断监控需求，不扫描脚本或创建入口清单。

## 训练监控知识

通过 resource 取得 pytorch-training-monitoring-integration、onescience-training-monitoring 和 native-tensorboard-monitoring 的真实正文；OneCode 另取 onecode-training-monitoring。任务卡统一维护正常流程和后端策略，各工具卡提供接口与示例。正常生成、提交和训练不额外执行 verify，也不要求召回监控验收契约；仅用户明确要求验证或诊断时读取 training-monitoring-verification。

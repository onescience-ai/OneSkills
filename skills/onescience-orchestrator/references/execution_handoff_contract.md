# Execution Handoff Contract

执行技能（`type=executor`）只接收当前步骤的明确任务，不重新规划整个用户目标。executor 拥有当前 step，不拥有全局工作流。专家召回和执行技能的正式派发统一由 `onescience-orchestrator` 完成；技能可以说明所需后续动作及建议承接技能，但不能据此自行调用 expert / executor。内部脚本、工具操作和 resource 召回仍按当前步骤与资源协议执行。

## Handoff 格式

`inputs.job_control.action` 可为 `submit_and_wait`、`submit_only`、`observe` 或 `cancel`。已有作业按原步骤、尝试和运行记录交接。带 `observation.in_flight_job` 的 `partial` 优先按 [作业生命周期](../../onescience-runtime/references/job-lifecycle.md) 续接。

Runsite 成功后，向依赖该站点的步骤传递同一回执的 `config_path`、`execution_target`、`target_identity` 和 `site_facts`。新执行使用[执行站点与环境交接](#执行站点与环境交接)。

模型生成时将当前 detail bundle 投影到 owner 已有的 `inputs`，从 `relevant_artifacts` 和 `resource_bindings` 引用证据。验证标准写 `completion_criteria`，显式监控按 [可选监控交接](optional_monitoring_handoff.md) 传递。每次委托继承任务范围。代码交付可执行授权的接口检查，禁止训练时不得执行训练 dry-run、参数更新或新试验。

涉及多个执行方时，编排器根据各步骤的 `completion_criteria`，交接适用的检查、对照对象与证据要求。验收结果按现有证据门禁更新状态。

### 业务入口执行交接

领域技能把可运行入口、命令参数、工作目录、业务输入、依赖和预期产物交回编排器。编排器将执行阶段的 `execution_skill` 绑定为 `onescience-runtime`，将入口与运行要求投影到 `inputs`，附上已核验的站点和环境配置，再正式派发。训练或推理请求沿用既有的 `runtime_request.json` 接口。数据处理、评估和其他业务执行可用同类结构化交接。

本地直跑和远端作业使用同一职责分工。已有业务 owner、任务、步骤、尝试和恢复记录沿原身份续接。Runtime 返回实际退出状态、日志及产物引用，编排器再把证据交给有专业验收职责的技能。代码或方案交付阶段携带未来入口时，仍可按当前步骤的授权准备文件。

### 执行站点与环境交接

将用户明确选择的环境模式和 Base 投影为 `environment_mode` 和 `base_environment`，必要时附站点已核验的环境配置。新执行缺省使用 Overlay。用户明确选择直接安装时传 `environment_mode=direct`。继续同一次执行时传 `resume_environment=true` 或原来的模式和 Base。Runsite 核定后，Installer 和 Runtime 使用同一环境回执。

步骤需要现成的软件能力时，由步骤负责人交接所需操作、候选入口和适用条件，由 Installer 在已绑定的实际运行环境中核验。步骤负责人依据回执判断是否满足要求，编排器派发复用已验证入口，或按所选实现确认的缺项续接依赖补齐。用户明确要求新建或修改的产物，仍按原步骤的交付要求派发和验收。

1. 在已授权的任务根选站。传递来源已确定的资源、已有站点约束和已知资源需求。让 Runsite 用 `runsite_config.py auto --task-dir <task_dir> --input <请求文件>` 写出任务级配置和回执。训练和推理从原运行请求将同一份 `resource_requirements` 传给 Runsite 和 Runtime。只有用户在请求中明确要求 CPU 执行时，才传 `accelerator_kind: cpu` 和 `user_cpu_request: cpu`。用户同时明确要求在本机用 CPU 直跑时，传 `run_site: local`、`accelerator_kind: cpu` 和 `user_cpu_request: local_cpu`。用户未指定设备时省略 CPU 选择字段，由 Runsite 自动选站。
   Overlay 有有效首选或唯一可用 Base 时，沿用 Runsite 自动绑定的 Base。收到 `choose_base_environment` 时，用宿主单选工具展示回执中的 Base 候选，将用户选中的 `base_environment` 加入原选站请求，由 Runsite 复验并绑定。收到 `choose_environment_mode` 时，同样使用回执中的候选，将用户选择的 `environment_mode` 与适用的 `base_environment` 加入原请求。选择 `direct` 时清除请求中的 Base 字段。宿主缺少交互工具时保存并返回 `partial` 回执及候选，等待调用方传回选择。收到 `resolve_environment_profiles` 时，补齐站点能力或按原约束另选站点。
2. Runsite 返回 `partial` 时沿其 `next_action` 续接选站。首次或换目标收到 `success` 后，用现有 `auto --verify` 只读核对任务配置、请求和回执，再以 `installer_reason=task_environment_binding` 派发 Installer，交接 `config_path`、`execution_target`、`target_identity`、`site_facts`、回执和业务依赖。Installer 在已绑定的目标环境完成探测，通过后复用，确认缺包后按原环境模式补齐。代码或数据就绪后再做依赖于具体入口和输入的预检，已有适用预检可复用。
   Installer 返回待选择状态时，按其 [环境选择流程](../../onescience-installer/references/direct/task-environment-binding.md#探测与选择) 处理 `next_action`。若交互由编排器承接，使用宿主工具收集绝对路径，通过 `inputs.selected_conda_prefix` 交回同一个 Installer 步骤复验。文件交接下将待选结果作为 `partial` 保存，在 `observation` 中记录 `next_action` 和 `candidates`，待调用方传入路径后恢复。
   首次提交原生 Slurm 作业时，由 Runtime 比较兼容队列。用户明确指定的分区用 `job_resources.partition` 传递。Runsite 的默认队列用于排序。Runtime 返回 `next_action=choose_slurm_partition` 时，交互模式和自主模式都通过宿主交互工具展示 `candidates` 里的队列、可用节点数及本次作业参数。用户选定后才把分区名作为 `selected_partition` 交回同一个 Runtime 步骤，沿用原尝试提交排队。文件交接下保存待选回执和候选，等待调用方传回选择。
   收到 `next_action=onescience-runsite`、`purpose=installer_ssh` 时，保留原任务、站点身份、授权与恢复点，按 [Installer 专用 SSH 配置](../../onescience-runsite/references/remote_runsite.md#installer-专用-ssh-配置) 派发 Runsite。用宿主工具显示 `choose_remote_target` 或 `ask_ssh_connection`。无交互工具时回传可恢复的 `partial`，附候选或表单字段。成功后把配置路径及 SSH 验证回执交回原 Installer 步骤，刷新后续环境绑定使用的 Runsite 回执。
3. Installer 用 `task_environment.py bind` 增量写回目标环境，回读配置和回执。编排器将输出的 `binding` 原样登记为 `Task State.execution_site`。配置路径固定为 `<task_dir>/.onescience/onescience.json`。写入失败或回读失败时，保留原业务步骤等待修复。
4. 准备目标站点资源或运行新业务入口前，设置 `active_step.execution_site_required=true`，用 `prepare_step_context.py` 装配 Runtime 交接。脚本核验执行方、Task State、磁盘配置和回执，并补齐站点字段。已存在的作业观察或取消沿原运行记录。
5. 同任务后续步骤复用有效的绑定。切换站点、分区、调度方式或接入渠道时，按原尝试确认提交状态后重新选站并绑定环境。站点仍有效而环境或入口变化时，只补相应环境核验。配置或回执缺失时，从原任务和站点请求补齐，保留原作业身份。

本地推理的容量预检失败时，消费 Runtime 的 Runsite 依赖。将原选站请求以 `execution_mode: slurm` 重新交给 Runsite，保留原业务步骤、尝试和资源约束，再按上面的步骤绑定新站点与预检证据。 [Runtime 预检回退](../../onescience-runtime/references/preflight.md#本地推理资源不足时重新选站)

```yaml
step_handoff:
  task_id: <任务ID>
  step_id: <步骤ID>
  attempt: <当前尝试次数，从 1 开始>
  execution_skill: <执行技能名称>
  step_goal: <本步骤目标>
  step_wallclock_budget_seconds: <步骤墙钟预算，autonomous_mode 下必填>
  execution_flags:
    autonomous_mode: <true|false>
    training_allowed: <true|false，继承用户约束，false 包含训练 dry-run/参数更新>
  task_context:
    user_goal: <用户最终目标>
    constraints: <约束列表>
    relevant_artifacts: <相关任务产物的引用，保留来源契约定义的字段>
  resource_bindings:
    - path: <资源路径>
      type: <资源类型>
      purpose: <用途>
  artifact_layout: <由编排器投影的目录角色，按需传入>
  inputs: <执行所需输入，根据动作类型可为空或包含具体字段>
  required_outputs: <要求输出>
  completion_criteria: <完成标准>
  completion_scope: <spec_delivery | code_delivery | scientific_result>
```

executor 优先在原生独立上下文中完成当前步骤；原生执行接口不可用时，可在当前智能体中把
唯一已选技能挂载为非持久化 `active_skill_context`。caller 最终只保留下文 `execution_result`
的正式字段；技能正文、references、内部工具日志和完整执行转录不写入持久上下文。大文本和日志
写入 `artifacts` 指向的文件。resource skill 的 `assets` 路径仍受资源协议限制，不能以任务产物规则绕过。

原生调用、同会话临时技能上下文及该 owner 启动的本地脚本共用正式回执。脚本退出码与日志作为执行证据，由当前 owner 核验并引用。若脚本只产出预测、指标或模型，按计划交有权判断的专业 owner 复用其产物并给出回执。

任务目录和专属交付要求遵循[任务约束与产物目录](task_output_layout.md)。

### 任务目录中的 HPC 软件准备

显式安装具名 HPC 软件，或运行该软件需要在任务目录内准备副本时，按软件名调用 `onescience-primitives`。使用 `intent: resource`、`resource_type: tool`、`filters.category: hpc_software` 和软件名 `filters.keyword`，取得 `matched_resources[].content.installation.packages` 以及构建、站点适配、安装、可执行入口和环境初始化资料。复用覆盖上述内容的原语回执。保留包地址与对应构建或变体的绑定。

纯 HPC 安装用已确认的目标和安装目录派发 Installer，缺少远端连接时按 `purpose=installer_ssh` 续接。含正式作业的任务沿选站流程绑定执行目标，在入口缺失时于 Runtime 预检前增加 Installer 依赖步骤。两条路径沿用 `step_handoff`，传入 `inputs.install_intent=hpc_software`、已召回的 `inputs.hpc_software_resource`、目标与目录约束，以及用户明确指定的 `inputs.package_url`（如有）。显式安装传 `inputs.hpc_install_scope=standalone`，任务目录准备传 `inputs.hpc_install_scope=task`。需要共享 Python 环境的其他步骤各自携带环境绑定。 [HPC 安装流程](../../onescience-installer/references/hpc/install-hpc-software.md)

具名 HPC 软件需要构建声明的 `isolated_runtime` 运行库时，核对依赖回执。缺少依赖时派发 Installer，传递已选构建与站点核验的组件来源。VASP DTK 26.04 使用本地原生单节点、单任务、单 DCU Slurm。将 `hpc_runtime_required: true` 写入对应 active_step。依赖准备、节点探测与正式执行回到同一业务步骤。[HPC 运行库与节点验收](../../onescience-installer/references/hpc/isolated-runtime.md)

Installer 返回安装成功及验证通过后，将 `install_result` 引用登记到原业务步骤，把安装回执中的入口路径和环境初始化方式绑定到 Runtime 的入口及业务依赖。继续原 Runtime 预检，适用的既有预检回执可复用。下载授权、软件来源或目标适配条件缺失时，记录 Installer 回执和恢复点，补齐后续接原步骤。已绑定的作业按原作业记录续接。

## 执行技能返回格式

```yaml
execution_result:
  task_id: <任务ID>
  step_id: <步骤ID>
  execution_skill: <执行技能名称>
  attempt: <当前尝试次数>
  status: <success | partial | failed | blocked | step_timeout>
  result_identity: <research_result | engineering_demo | smoke_test | not_a_result>
  artifacts:
    - path: <实际文件路径>
      kind: <产物类型>
  observation:
    summary: <当前动作的完成情况及结论范围>
```

产物引用保留对应协议已有字段。已有 `sha256` 要求的交接继续计算并校验，普通路径引用使用原格式。历史回执的 `skill` 在读取时映射到 `execution_skill`。

`failure_category` 在失败时提供；`result_identity_basis` 仅在身份/适用范围需要额外解释时提供，依据仍须能从正式证据核验。`observation.completed` 只补摘要不能表达的完成项；`missing`、`risks`、`next_recommendation` 只在有实际缺口、风险或后续依赖时提供。缺少可选字段按无该项处理，不要求空数组或 null。执行器返回 `events` 仅记录其内部实际发生的修复、重试或诊断；步骤开始/结束由编排器统一记，不重复生成。

状态与结果身份只在正式回执声明，专业产物不重复这些执行字段。`artifacts` 登记当前实际交付文件；专业文件引用上游来源及决定性事实，不复制整份回执。默认一份主结果，逐样本表、图、附件、导出清单等按当前 `required_outputs` 或真实下游需要生成。科研证据包/索引和已审终稿的结构化结论属于专门的必要产物，仍遵守其证据绑定。


`execution_result` 是当前技能上下文的释放边界。技能仍有自身职责内且无需其他业务技能的操作或验证时继续执行；需要其他 expert / executor 的产物时，保存已完成内容和恢复位置，返回缺项与建议，由编排器派发依赖。结果已持久化并由 caller 接收后，独立执行上下文结束，或从下一次模型请求卸载
`active_skill_context`。后续再次需要同一技能时，根据 Task State、handoff 和任务产物重新调用，
不保留上一次调用加载的技能正文。

**授权与约束传递**：用户原始要求、会话已有连续执行授权、输出目录和禁止训练必须传到每个
executor。已有明确授权不重新确认；未决科学值仍保留未决，自主执行不等于允许猜测。

**result_identity 与状态判定约束（C/D 层门禁）**：

- `completion_scope=spec_delivery|code_delivery` 的纯交付步骤按文件和约定检查验收，可返回
  `status=success`，但 `result_identity=not_a_result`，仅表示规格/代码交付完成。不得据此宣称
  科研 PASS。科研结果的下面各项判据不要求源码或文档本身成为 `research_result`。

- `result_identity ∈ {engineering_demo, smoke_test, not_a_result}` 的 step：状态只能标 `DEMO_PASS` / `PARTIAL` / `BLOCKED`，**禁止标 PASS**；其输出禁止进入最终报告「关键发现/科研结论」段，只能进入「方法演示/脚手架」段并前置「以下为演示输出，不构成本次科研结论」；下游依赖其产物的 step 自动继承 `not_a_result` 身份。
- **输入门禁 ≠ 结果身份门禁**：用户确认「使用默认示例/典型参数/推荐值」只解除 input_gate（允许用默认值继续执行），不解除 result_identity_gate——默认值跑出的产物仍是 `engineering_demo`，不得申报 `research_result`。
- 验证类 step（网格独立性/能量守恒/可复现审计/指标对标等）判 FAIL/PARTIAL 时，orchestrator 自动回退其上游已标 PASS 的 step 为 `UNVERIFIED`/`PARTIAL`（D 层级联回退，写 `validation_rollback` event）；executor 不得在验证失败后仍申报上游产物 PASS。
- 要求实际科研结果的父任务，`status=complete` 须有覆盖全部原目标的专业完成回执，并满足适用的结果身份、验证与交付门禁。动作 `success`、tier 通过或报告生成均不充分。仍有待办时保持 `in_progress`，按 [反馈后的意图调度](intent_followup.md) 续接；真实停止才依据范围与正式回执记有限交付、预算型 `partial` 或外部阻断 `blocked`。纯交付与逐主张分支沿各自既有例外验收。

显式进入[科研实验闭环](research_campaign.md)时采用该流程的逐主张终态判据。编译、审查、报告渲染是可独立验收的 `not_a_result` 交付，不将已核验的原始证据降为演示；普通步骤与任何科研证据仍受上述身份约束。

## Step Owner、依赖建议与统一调度

- `step_handoff.execution_skill` 是当前步骤的权威 owner；当前步骤被选定为 `executor_step` 后，orchestrator 正式 dispatch 给该 owner。若 owner 判断需要调整，先回到新一轮 planning / selection。
- `execution_result` 是 `executor_step` 的正式完成回执；caller 以该回执更新 observation，而不是用自身工具结果替代 executor-owned 步骤。
- 接收回执时将步骤、尝试及 owner 与当前 handoff 对照。科研条件有适用的候选、参照、协议、数据角色绑定时，以正式规格和产物引用核对。相同身份和内容的终态回执可复用一次结果，冲突回执交原 owner 核验。在途转终态仍沿原作业续接。
- executor 在 `observation.missing` 写依赖缺口，在 `next_recommendation` 说明所需动作、理由、输入产物、验收条件、建议承接技能（可选）及原任务恢复位置。建议不是 dispatch，也不自动扩大授权、预算或工作流。
- orchestrator 按当前完整能力清单、计划、授权和依赖核对建议，选择并正式派发对应技能。已有计划可直接续接；只有需要新专业判断时才重新召回专家。专家不提供执行方建议。
- 依赖可由现有能力补齐时，当前步骤通常以 `partial` 返回已交付内容及缺项，不伪报成功、不仅因需交接就要求用户确认。真正缺少授权、资源或不可取得的必需输入时才按原状态契约报告 `blocked`。
- 编排器记录依赖步骤与原步骤的产物关系、独立执行身份和恢复条件。依赖完成后以新 handoff 续接原 owner，保持原任务、试验和作业绑定；补依赖不等于批准重试，不重做已验收动作、不重复预留或提交。
- `capabilities.downstream` 和技能正文中的承接者只描述可能的依赖与建议，不构成自主调度授权。旧窄委托条款按本节解释为由编排器组织的依赖与恢复，不再授权技能自行串联业务技能。
- 运行通道歧义、环境依赖、下一业务阶段归属、跨技能后续链路均交回编排。Runtime 自身职责内的命令执行及状态读取仍由 Runtime 完成，资源召回沿用资源协议。

## 常见执行技能的职责（仅用于 handoff 便利摘要，不是权威边界来源）

本节只用于帮助上游快速组织 handoff 字段，不是 orchestrator 判定 executor 职责边界、排他范围或明确不负责事项的权威来源。

- 最终 scope / exclusivity / non-responsibility 判断，只以 `discover_skill_metadata.py` 从 frontmatter 返回的 `name`、`description`、`type`、`capabilities` 为路由依据；无法判定时返回路由歧义，不读取候选 SKILL.md 正文。
- 若本节简写摘要与 executor 自身 `SKILL.md` 冲突，以 executor 自身 `SKILL.md` 为准。
- 技能名称和 `description` 用于初筛；`capabilities` 元信息用于最终任务拆分。

### onescience-coder
- 接收：step spec、资源路径、目标目录、运行时参数（数据源路径、输出路径等）
- 执行：生成或修改代码
- 返回：代码产物、静态检查结果、未验证风险
- **重要**：生成的代码必须从函数参数、命令行参数或配置文件读取路径，不得硬编码或从环境变量推断默认值

示例 handoff：
```yaml
step_handoff:
  step_id: "implement_data_processing"
  execution_skill: onescience-coder
  step_goal: "实现 ERA5 数据处理脚本"
  inputs:
    parameters:
      source_dir: "/public/onestore/ERA5"
      output_dir: "./processed_data"
      variables: ["temperature", "pressure"]
      time_range: ["2020-01-01", "2020-12-31"]
  required_outputs:
    - "数据处理脚本，从参数读取 source_dir 和 output_dir"
    - "生成的代码应支持命令行参数或配置文件传入路径"
```

生成代码示例：
```python
# 正确：从参数获取
def process_data(source_dir: str, output_dir: str, variables: List[str]):
    ...

# 错误：硬编码或环境变量推断
source_dir = os.environ.get("ONESCIENCE_DATASETS_DIR", "/public/onestore")
source_dir = os.path.join(source_dir, "ERA5")
```

### onescience-paper-repro
- 接收：当前任务目标、用户明确要求、论文来源、输出约束，以及用户/上游显式提供的
  acceptance contract 或 evaluation artifacts（如有）
- 执行：意图审计、全文获取、逐字段充分性判断、必要的官方仓库只读补证、结构化提取、
  同一规格内的实现契约、核验和落盘交接门禁
- 返回：唯一 `reproduction_spec.md` 的路径、SHA-256、conflicts、按实验/阶段及
  构建/运行影响分类的 unresolved、recommended consumer；不得再要求旧版独立任务书/JSON 契约
- 完成后必须回 orchestrator observation/planning；不得在同一回执中附带 coder 生成的源码、
  trainer 训练结果或 infer 评测结果，也不得把 `next_action` 固定为 coder

paper-repro 优先通过原生智能体 / skill 执行接口调用；接口不可用时，在 metadata 路由已明确
选中它之后临时挂载其正文执行，并在正式结果持久化后卸载。不把加载 primitives、直接 webfetch PDF 或复述 prompt 记作执行了该技能。
来源获取失败或全文未核验不得以“prompt 已完整”跳过。
可交接时，将已验收的规格作为 `relevant_artifacts` 中 `kind=reproduction_spec` 的引用传给 coder，沿用规格已有的路径及 SHA-256。冲突和未决范围见规格与来源回执。coder 读取绑定的规格并校验散列。`partial` 时继续独立可实现模块，保留受阻部分。
代码请求只有在所需源码/配置实际存在、非空且约定验收完成后才满足；未决必填值导致构建或运行
受阻时明确返回 `partial`，不得将静态通过等同于可运行。

### onescience-runtime
- 接收：可运行入口、配置、执行目标
- 执行：preflight、execute、status、logs、diagnose
- 返回：运行证据、失败分类

### onescience-installer
- 接收：环境缺口、目标后端、安装 profile
- 执行：安装、修复或验证环境
- 返回：安装结果、环境状态

## 显式训练监控需求

该需求沿用 inputs/task_context/required_outputs/completion_criteria 交接，按 `optional_monitoring_handoff.md` 保留用户原话、接入/查看/诊断范围和运行授权。代码接入、监控采集、训练作业和展示分别写入 observation；不新增监控顶层执行状态，不把代码 success 当作事件或展示通过。

## Observation 处理

- success：写入 artifacts 和 events，交给 orchestrator 基于最新 Task State 判断是否需要继续规划下一步
- partial：记录已完成部分、缺失项和残余风险；orchestrator 先回到 observation/planning，再重新选择一个新的 next_step。若当前修复动作仍属于某个 executor-owned 范围，继续通过对应 executor dispatch。
- failed：记录失败证据和 `failure_category`。orchestrator 根据 failure_category 选择策略：
  - `transient` → 指数退避重试（最多 2 次）
  - `code` → 委托 onescience-coder 修复后重试（最多 2 次）
  - `environment` → 委托 onescience-installer 修复环境后重试
  - `scientific` → 携证据回专业规划，正常指标未达不视为运行失败；`dependency` → 组织可补依赖并续接原owner，真实不可消除阻断才blocked
  - `platform` → 阻塞后重试 1 次，仍失败则 block
  - `unknown` → 进入 diagnose 后根据诊断结果再判定
- blocked：记录阻断原因和所需用户输入；只有阻断被解除后才允许继续
- step_timeout：步骤超过 wallclock 预算，写入 event，进入 blocked。恢复后 budget 翻倍，attempt 递增后重新执行。

- 执行技能返回的结果只表示当前步骤的观察输入，不等同于直接跳转到下一条 executor 链路；后续由 orchestrator 基于最新 Task State 重新选择。

## 当前意图与后续需求

步骤回执仅关闭当前动作。主控在正式结果后按intent_followup.md更新待办意图；新专业判断需求交专家，已有完整规格直接匹配executor。可通过prepare_step_context.py的intent_aspect_keys、latest_observation、campaign_round选择器携带当前相关方面、最新观察及轮次投影；工具拒绝旧事实覆盖当前状态，不自行做科研判断。execution_allowed=false是整体运行禁止，training_allowed=false仍禁止任何训练；允许的检查/推理需继承明确授权。

继续/停止建议须说明适用范围、理由和需要的事实；评测动作成功但checks违反不自动导致父任务结束。后继轮次按Runtime账本的open_round回执投影后续接，旧确认数据不因此恢复独立性。

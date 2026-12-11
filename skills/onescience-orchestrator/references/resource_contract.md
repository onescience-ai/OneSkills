# Resource Contract

## Primitive Unification Extension

The resource contract now treats `primitive` as the common representation for reusable scientific capabilities. A primitive may be first-party OneScience content or a third-party tool, package, database, service, dataset, workflow pattern, output format, or validation contract.

`type=resource` skills should keep returning the existing `resource_retrieval_result` envelope for compatibility. Each `matched_resources[]` item may additionally include:

```yaml
primitive_id: <stable identity such as bio.tools.scanpy>
category: <models | components | datapipes | datasets | tools | hpc_software | databases | services | application | visualization | workflow-planning | contracts | output-format | training>
provider:
  kind: <first_party | third_party_open_source | third_party_commercial | community | internal>
  name: <provider name>
provenance:
  distilled_from: <source skill, repository, upstream docs, or catalog record>
  copied_execution_assets: <true | false>
requirements:
  runtime: <python/package/system/service requirements, optional>
knowledge_assets:
  - path: <relative path under the primitive>
    title: <reference title>
    purpose: <what the reference is for>
    source: <source file or upstream document>
    sha256: <integrity hash>
    media_type: <MIME type>
contracts:
  resource_output: resource_retrieval_result
  execution_asset_policy: sha256_whitelist | none
```

Callers must treat these fields as metadata for planning and binding. They still consume resource substance only from `matched_resources[*].content`, and they still must not bypass a resource skill by directly reading `assets/`.

Knowledge companions are requested separately from execution assets:

- `content_request: "参考资料"` or `"扩展知识"` returns the declared knowledge-asset index and selected reference content.
- `content_request: "完整内容"` returns the four core primitive documents plus the knowledge-asset index, but does not automatically return every reference file or any executable file.
- `content_request: "完整参考资料"` returns declared reference files after path, size, and SHA-256 checks.
- Knowledge assets never grant execution permission. Execution still requires `include_execution_assets: true` and the execution whitelist.

Compatibility rule: legacy resource types such as `model_primitive`, `component_primitive`, `datapipe_primitive`, `application_primitive`, `tool_primitive`, and `visualization_primitive` remain valid. New categories should use `<category>_primitive` when a specific type is needed, or include `category` explicitly when preserving an older `type` value.

When `knowledge_assets` are present, a full resource result may include:

```yaml
content:
  metadata: <metadata.json content>
  spec: <spec.md content>
  usage: <usage.md content>
  workflow_planning: <workflow_planning.md content>
  knowledge_assets:
    - path: <declared relative path>
      title: <reference title>
      purpose: <reference purpose>
      source: <source locator>
      sha256: <expected hash>
      status: <available | materialized | unavailable | failed>
      content: <checked reference text, when requested and small enough>
```

本文档定义所有技能调用 type=resource 技能时的统一输入输出格式。

## 核心原则

- **统一接口**：所有技能使用相同的输入输出格式
- **可扩展性**：支持未来新增资源类型和内容维度
- **按需获取**：通过 `content_request` 指定需要的内容类型

## 调用方合规约束

- **唯一入口**：资源知识只能通过调用 `type=resource` 技能获取。
- **禁止绕过协议**：调用方不得在资源请求/返回闭环之外自行读取、消费 `assets/`。资源技能按请求执行的内部枚举、过滤、读取是召回流程的一部分，不受此禁令限制。
- **只消费契约返回内容**：调用方只能消费 `resource_retrieval_result.matched_resources[*].content` 中承载的资源内容。
- **路径仅为元数据**：`path` / `name` / `type` / `why_matched` / `limitations` 仅用于标识、匹配说明和绑定，不构成直接读文件授权。**唯一例外**：`intent=provision` 类物化结果中的 `provisioned_resources[*].local_path` 是已落盘事实（带 `content_digest` 与 `verification`），调用方可直接读取该目录；详见下文「资源物化扩展」。
- **允许的本地读取例外**：技能可以读取自身的非资源参考文档或运行初始化资产；该例外不适用于任何 `type=resource` 技能的资源资产目录。

### 内容不足时的唯一替代路径

摘要不足时，不得沿 `matched_resources[*].path` 读取文件。必须重新调用对应 resource 技能，并把缺失内容写成精确 `content_request`，例如“返回训练入口接口、配置 key 与字段依赖”，而不是笼统写“更多内容”。补召仍不足时：

1. 在 Task State 写入 `resource_insufficient`，包含 resource 名称、已请求内容、仍缺字段和对当前步骤的影响。
2. 由 orchestrator 选择缩小范围、其它合法来源、重规划或 `blocked`。
3. 不得用 `Read` / `Glob` / `Grep` / `Bash` 直读 `assets/` 作为 fallback。

### 文件工具调用前置检查

检查规范化目标路径及间接构造的路径是否涉及 resource `assets/`。涉及时，依据已有 `resource_retrieval_request`、目标资源技能的检索流程和本次请求范围判断：内部检索允许继续；绕过协议的读取才拦截并记录 `resource_asset_access_blocked`，随后改用精确资源请求恢复执行。

resource 技能必须先运行 orchestrator 的 `scripts/discover_skill_metadata.py` 读取 frontmatter（见 `skill_metadata_contract.md`，不调用原生元信息接口），按 `name`、`description`、`type`、`capabilities` 选择。优先通过原生智能体 / skill 执行接口调用；接口只加载说明或不能执行时，可在 caller 中只挂载已选 resource 技能的非持久化正文，完成正式 result 后从下一次模型请求卸载。请求应包含任务需求、检索范围和内容需求；调用方只消费正式 result，不沿返回的 resource path 自行深读。宿主既不能原生执行也不能动态裁剪临时上下文时，才记录调用能力缺失。

若已发生协议外读取，仅丢弃未经资源技能核验的内容及其派生结论，通过资源技能重新获取后继续；不因该事件终止整项任务。无法补齐时记录具体 `resource_insufficient` 并按内容不足规则处理。

恢复时若 Task State 仍保存旧版 `resource_asset_access_blocked` 且 action 含 `terminate/终止`，该 action 仅是历史记录，不是当前控制指令。按 `task_state_contract.md` 追加迁移事件、重做正式召回并继续；不得保留 termination gate 或要求用户另行授权 fresh execution。

## 统一输入格式

```yaml
resource_retrieval_request:
  user_request: <用户需求描述>
  task_state_summary: <任务状态摘要，可选>
  intent: <resource | task | workflow | scenario | provision，可选>
  content_request: <内容需求，可选>
  filters: <过滤条件，可选>
    domain: <领域过滤，可选>
    keyword: <关键词过滤，可选>
```

### 字段说明

- `user_request`：必填，用户的需求描述
- `task_state_summary`：可选，当前任务状态摘要
- 训练知识用 `intent: resource` 调用 `onescience-primitives`，以 `filters.domain` 限定已知领域（`general|bio|matchem|cfd|climate`），`filters.keyword` 指定主题或模型名，`content_request` 写清要返回的正文、具体问题，以及已知的版本/训练模式。指定模型时区分「训练知识」「调优知识」和「完整训练知识」；模型/数据/工具接口仍按各自原语另取。通用知识需要时单独以 `general` 请求，不能替代领域或单模型正文。只消费正式返回的 `matched_resources[*].content`；有缺口按本协议补召，不沿 `path` 查阅文件。
- `intent`：可选，取 `provision` 时请求的是**把资源取到本地**而非召回知识，走下文「资源物化扩展」；其余取值与缺省都是知识召回
- `content_request`：可选，用中文自然语义描述需要的内容类型
  - 留空或不填：返回资源摘要（默认）
  - 自然语言描述示例：
    - `"使用说明"` / `"如何使用"` / `"使用方法"`
    - `"模型原理"` / `"实现原理"` / `"架构说明"`
    - `"接口规格"` / `"API 文档"` / `"参数说明"`
    - `"配置说明"` / `"如何配置"` / `"配置方法"`
    - `"工作流规划知识"` / `"规划决策"`
    - `"完整内容"` / `"全部内容"` / `"所有信息"`
  - resource 技能会理解中文自然语义并返回对应内容，不限于以上示例
- `filters`：可选，用于快速过滤资源
  - `domain`：可选，领域过滤，如 `"气象"` / `"生信"` / `"材料"` / `"流体"`，非该领域的资源将被快速排除
  - `keyword`：可选，关键词过滤，如 `"预报"` / `"蛋白质"` / `"势函数"`，不包含该关键词的资源将被排除

## 统一输出格式

```yaml
resource_retrieval_result:
  status: success | partial | failed
  query_summary: <需求摘要>
  detected_domain: <领域>
  task_intent: <任务意图>
  matched_resources:
    - type: <具体资源类型>
      path: <资源路径>
      name: <资源名称>
      why_matched: <匹配理由>
      limitations: <使用限制>
      content: <完整的结构化内容或文本>
```

### 在线兜底证据扩展（online_evidence，A 层门禁锚点）

当 resource 技能检测到 `knowledge_gap=true` 时，先按缺失知识分类：模型/数据集说明优先魔搭 README，其他知识或剩余缺口交 online-knowledge（文献深读复用 live-literature）。实际触发文献检索时追加下列 `online_evidence`，供 orchestrator 做 A 层 domain_match 门禁：

```yaml
resource_retrieval_result:
  knowledge_gap: <true|false>
  online_evidence:
    citations: [ "[n] 标题 | venue | year | doi | domain_match=<exact|adjacent|cross_domain> | evidence_level=<full-text|abstract-only>" ]
    grounded_facts: [ "事实陈述（标注 [n] 出处 + 该文献 domain_match）" ]
    domain_match_summary: { exact: <int>, adjacent: <int>, cross_domain: <int> }
```

- 每条 `citations` 必须带 `domain_match ∈ {exact, adjacent, cross_domain}`；orchestrator 消费 `online_evidence` 时，`domain_match=cross_domain` 的文献只能作方法学参考，不得作为本次任务的参数/阈值/几何/工况来源。
- 实际走文献通道且 `domain_match_summary.exact=0` 时，orchestrator 必须要求 resource 技能触发第二轮更精准的场景锚词检索，仍为 0 则在检索结果中标明域匹配限制，并将依赖该证据的参数降级为 `literature_candidate` 或 `pending_user_confirmation`（见 planner_contract.md B 层门禁）。
- 字段级定义以 `onescience-primitives` / `onescience-live-literature` 各自 SKILL.md 为准；本段仅为 orchestrator 侧消费锚点。

### 仓库 README 证据与覆盖状态

本地缺口中涉及模型/数据集说明时，primitives 优先通过魔搭官方 OpenAPI 获取 OneScience README，新增：

```yaml
resource_retrieval_result:
  knowledge_gap: true                    # 保留本地缺失事实
  retrieval_id: <本轮唯一 ID>
  online_fallback: modelscope            # 还可为 modelscope_then_online_knowledge
  fallback_resolution: resolved         # not_applicable | resolved | partial | unresolved
  remaining_gaps: []                     # partial/unresolved 时列出具体未支持的知识
  online_evidence:
    repository_docs:
      - provider: modelscope
        repo_type: model                # model | dataset，与 task_intent 分开
        repo_id: OneScience/<name>
        source_url: <canonical 仓库地址>
        retrieved_at: <UTC 时间>
        verified_online: true
        evidence_level: repository-readme
        readme_sha256: <正文 hash>
        receipt_path: <本轮 readme_result.json 绝对路径>
        readme_path: <README.md 绝对路径，仅溯源>
        content: <按请求组织的真实正文/摘要，上层通过 content 消费>
```

`online_evidence` 非空不等于需求已经覆盖：resolved 且无剩余缺口、有真实证据才避免重复检索；partial/unresolved 只补剩余知识并保留已有文档。未带覆盖字段的旧结果需逐项判断。README 文档不进入 matched_resources 冒充本地卡，不伪造 DOI、全文等级或 domain_match；其使用规格有仓库出处即可，文献 exact=0 二轮门禁只用于实际调用的文献通道。效果声明不能当成本轮实验证据，结构坐标仍遵守回验约束。

缺口状态快照包含 `session_id/retrieval_id/knowledge_requests/fallback_resolution/remaining_gaps/repository_receipts/online_receipts/coverage`。`remaining_gaps` 使用稳定知识 ID；coverage 逐项指向回执和真实内容摘录。在线通道准入需模型/数据集的本轮魔搭尝试凭证，执行放行另核对真实检索回执及覆盖；不能只凭 search found 或技能加载放行。字段、任务目录绑定与失败降级见 [共同门禁协议](../../onescience-primitives/references/knowledge_fallback_protocol.md)，魔搭命令及官方来源见 primitives `references/modelscope_fallback.md`。

当在线查证走 `onescience-online-knowledge` 时，`online_evidence` 追加 `knowledge_items[]`（统一 schema 见该技能 SKILL.md 第三节），把三类承重知识 + 先验兜底都结构化承载：

```yaml
resource_retrieval_result:
  online_evidence:
    knowledge_items:
      - key: <槽位名，如 alpha_glycine_structure / ENCUT>
        channel: <literature|structure|software-param>
        provenance: <DOI:... / COD:<id> / software-doc:<tag> / model-prior(no online hit: <原因>)>
        source_type: <literature|database|software-doc|model-prior>
        evidence_level: <full-text|abstract|db-record|curated-ref|prior>
        verified_online: <true|false>
        self_verified: <true|false>   # structure 通道：化学式回验是否通过
        domain_match: <exact|adjacent|cross_domain|null>
        confidence: <high|medium|low>
```

- 消费规则：`verified_online=true` 条目可直接作承重参数并引用其 `provenance`；`source_type=model-prior` 条目允许继续用（不因缺知识 blocked），但方案/报告须原样保留 `⚠ 未经在线核实`，**严禁把 model-prior 的坐标/参数冒充为 literature[n] 或 COD 出处**。
- `channel=structure` 且 `verified_online=true` 的前提是 `self_verified=true`（COD 化学式回验通过）；`source_type=software-doc` 不要求 domain_match/[n]，走软件文档出处。

### 字段说明

- `status`：召回状态（success/partial/failed）
- `matched_resources[].content`：resource 技能根据 `content_request` 组织的内容，格式灵活；这是调用方唯一允许直接消费的资源内容载体
- `matched_resources[].path`：资源标识或来源路径，仅用于追踪和绑定；调用方不得据此直接读取底层资源文件

### content 字段格式说明

`content` 的内容由 resource 技能根据 `content_request` 灵活组织：

**1. 默认（content_request 为空）**：返回简短摘要文本
```yaml
content: "Pangu-Weather 是一个基于 3D Earth-Specific Transformer 的全球气象预报模型，支持 1-7 天预报。"
```

**2. 请求特定内容**：返回对应的文本或结构化内容
```yaml
# content_request: "使用说明"
content: "使用 PanguModel.from_pretrained() 加载模型，输入 ERA5 格式的气象场数据..."

# content_request: "模型原理"
content: "Pangu-Weather 采用 3D Earth-Specific Transformer 架构，通过..."
```

**3. 请求完整内容（content_request: "完整内容"）**：返回结构化的多字段内容
```yaml
content:
  summary: "Pangu-Weather 全球气象预报模型"
  principle: "基于 3D Earth-Specific Transformer..."
  usage: "使用 PanguModel.from_pretrained()..."
  api: "输入: (batch, time, lat, lon, var), 输出: (batch, time, lat, lon, var)"
  config: "需要配置 model_path、input_variables、output_variables"
  limitations: "仅支持 0.25° 分辨率，需要 GPU 推理"
```

## 资源物化扩展（`intent=provision`，`onescience-resource-fetch`）

`type=resource` 现有两个技能，共用同一信封但职责不同：`onescience-primitives` 回答"这个资源是什么/怎么用/什么参数"（知识召回），`onescience-resource-fetch` 回答"这个资源在本地哪个路径可用"（按评估从共享目录 / ModelScope / HuggingFace / 官网直链择一物化到本地统一缓存，ModelScope 为默认但非唯一最优来源）。判据是调用方关心的是**内容知识**还是**落盘路径可用性**：缺权重、缺数据集、要准备训练数据走后者；要规格说明、参数惯例、工作流规划走前者。两者都要时先物化再按资源卡消费，不互相替代。调用方只给任务、连资源名都没有时，可只发 `user_request`（`intent=provision`）而不填 `provision_spec`，由 `onescience-resource-fetch` 按 `resource_planning.md` 做任务级资源规划：自行拆需求、派生逻辑名、检索并打分择优，全程不回问用户。

请求扩展（字段细则以 `onescience-resource-fetch/references/provision_contract.md` 为准）：

```yaml
resource_retrieval_request:
  intent: provision
  provision_spec:
    - name: <逻辑资源名>      kind: dataset | model
      repo_id: <可选，最高优先级>    source_dir: <可选，显式本地目录>
      required_files: [<必需文件通配式>]   min_bytes: <大小下界，可选>
      allow_download: <默认 true>        allow_name_search: <默认 true>
      search_query: [<任务级检索短词，可选>]   task_hint: [<任务描述原文，可选，参与打分>]
      max_repo_bytes: <自动择优体积上限，默认 8 GiB>   candidate_attempts: <最多试几个候选，默认 3>
      strict_name: <默认 false；true 时多同名不代作选择>   allow_gated: <默认 false>
```

结果扩展：`task_intent=resource_provision`，附 `provisioned_resources[]`（`local_path`、`resolution_method`、`repo_id`、`repo_id_source`、`files`、`bytes`、`content_digest`、`verification`、`limitations`；走过站内检索择优时另附 `selection`＝{chosen,score,reasons[],alternatives[],excluded[],searched[]} 与 `fetch_attempts`＝[{repo_id,repo_id_source,outcome,files,bytes}]）与 `missing_resources[]`。

消费规则：

- `provisioned_resources[*].local_path` 可直接读取并写入 `Task State.resource_bindings`（`resource_type` 取 `dataset`/`model`，`path` 取 `local_path`，并保留 `repo_id` 与 `content_digest` 供复现追溯）。
- `resolution_method` 说明数据从哪来：`explicit_path`（调用方给的）、`cache_hit`（统一缓存命中）、`local_probe`（工作区/注册表里的其它路径）、`shared_find`（有界共享目录按名 find 命中的现成副本）、`modelscope_fetch`/`huggingface_fetch`/`url_fetch`（本次真的走了网络，`provider` 进一步区分 modelscope/huggingface/url）。前四种（explicit/cache/local/shared）**未发生**网络请求，不得在报告里描述成"已下载"。`repo_id_source=name_search`（只给裸名、默认约定仓库不存在、由官方检索定位到逐字同名仓库）与 `name_search_ranked`（只给任务或裸名、按元数据打分自动择优命中）都表示换过仓库，配套 `warnings` 与 `selection.reasons` 写明原委；这只可能发生在 `modelscope_fetch` 段，额外花的是若干次不传输数据的只读查询（长句 0 命中时脚本会自动拆词重试）。转述给用户时必须带上选中的 `repo_id` 与主要 `reasons`，不能只报本地路径。
- `missing_resources` 非空即视为该资源缺口未闭合，按 `reason` 分流：`backend_unavailable`/`network_error` 交 `onescience-installer` 或重试；`repo_not_found`/`authentication_failed` 是需要用户介入的硬约束（记 gap / 走提问协议）；`repo_ambiguous` 只在调用方显式 `strict_name=true` 时出现，此时把同名候选列在 `details.candidates` 由调用方选定 `repo_id`（默认非 strict 不报此因，而是自动择优并逐候选降级重试）；`no_selectable_repo`（有候选但都需凭据或超 `max_repo_bytes`）出路是配凭据 + `allow_gated`、放宽 `max_repo_bytes`、或显式 `repo_id`；`resource_plan_empty`（只给任务且规划 + 两轮检索都无候选）需补更具体的领域/模态/检索词；`verification_failed` 保留已落盘路径与逐项 checks，由调用方决定换 `repo_id` 还是补 `revision`。
- **禁止**在物化失败时用占位数据、示例文件或随机张量凑出可用目录（对应 `evidence_gates.md` 的 fabricated 禁令）；不得把 `status: failed|partial` 改写成 `success`。
- 取回的原始资源若还需格式标准化，把 `local_path` 作为 `source_dir` 交给 `onescience-data-standardizer`，其 AI-Ready 注册由该技能的 `data_management.json` 维护，与本技能的 `resource_registry.json` 互不覆盖。

## 使用场景

### orchestrator 调用（获取摘要）

```yaml
resource_retrieval_request:
  user_request: <用户目标>
  task_state_summary: <Task State 摘要>
  content_request: "摘要"
  filters:
    domain: <领域过滤，可选>
```

## 资源使用

### 意图识别阶段

使用 `matched_resources[].content`（摘要形式）理解用户意图。

### 专家召回阶段

将 `matched_resources` 传递给专家技能作为上下文，专家基于资源摘要规划步骤。

### 资源绑定阶段

从 `matched_resources` 选择当前步骤需要的资源，记录到 `Task State.resource_bindings`：

```yaml
resource_bindings:
  - resource_type: <资源来源类型>
    path: <资源路径>
    name: <资源名称>
    purpose: <用于哪个步骤>
```

## 在 orchestrator 中使用资源

### 意图识别阶段

使用 `matched_resources[].content`、`type`、`why_matched` 理解用户意图：

```yaml
intent_profile:
  domain: <基于资源类型推断>
  task_goal: <基于资源摘要理解>
  intent_aspects: <基于资源匹配理由识别>
```

### 专家召回阶段

将 `matched_resources` 传递给专家技能作为上下文，专家基于资源摘要规划步骤。

### 资源绑定阶段

从 `matched_resources` 选择当前步骤需要的资源，记录到 `Task State.resource_bindings`：

```yaml
resource_bindings:
  - path: <资源路径>
    type: <资源类型>
    purpose: <用于哪个步骤>
    selected_by: <orchestrator | planner | executor>
```

### 执行交接阶段

将绑定的资源标识和已获取内容传递给执行技能；若执行技能需要更深内容，必须重新调用对应的 `type=resource` 技能获取，不得沿着 `path` 直接读取资源资产文件。

## 资源召回合规检查（阻塞性）

在 orchestrator 阶段一（资源召回与意图识别）中，调用方必须通过以下检查点后方可进入下一阶段：

- [ ] 已向 type=resource 技能发出 `resource_retrieval_request`
- [ ] 已收到 `resource_retrieval_result` 并确认 `status`
- [ ] 涉及 resource `assets/` 的操作属于已发起请求的资源技能内部检索；协议外读取已丢弃其未核验结论并通过正式召回恢复，不以历史偏差终止任务
- [ ] 调用方只基于 `matched_resources[*].content` 消费资源内容，未在契约外引用、概括或拼接资源内容
- [ ] 调用方不得在输出 `resource_retrieval_request` 之前消费原语内容
- [ ] 若资源内容不足，已通过精确 `content_request` 补召或记录 `resource_insufficient`，未 fallback 到直读 `assets/`
- [ ] 若为 `intent=provision`：只消费 `provisioned_resources[*].local_path` 与 `verification`，缺失时按 `missing_resources[*].reason` 分流，未把部分/失败结果当成功继续

## 资源冲突处理

- **多个候选**：保持为 candidate，交由专家融合阶段排序
- **契约冲突**：标记为 conflict，不要自行融合
- **需要详细内容**：在 handoff 中说明还缺少什么内容，由执行技能重新调用对应的 `type=resource` 技能获取

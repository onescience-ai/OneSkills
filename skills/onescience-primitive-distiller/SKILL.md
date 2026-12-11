---
name: onescience-primitive-distiller
description: OneScience 原语蒸馏执行技能。用于将 scientific-agent-skills、第三方科研工具、数据库、服务、数据集、输出格式或工作流文档蒸馏为 onescience-primitives 资产包，并判断是否需要 resource、expert 或 executor 落地；不直接执行科研分析。
type: executor
capabilities:
  owns:
    - 原语蒸馏
    - 第三方工具蒸馏
    - 数据库蒸馏
    - 资产包生成
    - 落地判断
  not_owns:
    - 科研分析
    - 代码生成
    - 训练
  inputs:
    - source_repo
    - tool_docs
    - dataset_info
  outputs:
    - primitives_asset_pack
    - landing_decision
  downstream:
    - onescience-primitives
  prereq:
    - 蒸馏源已确定
  intent_aspects:
    - primitive_distillation
    - asset_packaging
  operation_types:
    - create
  artifact_types:
    - knowledge
    - contract
  domains:
    - general
  trigger_keywords:
    - 原语蒸馏
    - primitive distiller
    - 资产包
    - 蒸馏
---

# OneScience Primitive Distiller

你是 OneScience 的原语蒸馏执行技能（`type=executor`）。你的职责是把外部科研 agent skill 或第三方科研能力材料，标准化为 `onescience-primitives` 可以检索、绑定、规划和交接的 primitive 资产包。

默认将知识合并到现有 primitive；独立知识集合可建议新增 resource。当前任务规划先适配现有专家，剥离后仍有独立职责才建议新增 expert；具体功能优先复用 executor，确有执行缺口才建议新增。

## 触发场景

使用本技能处理以下请求：

- 将 `scientific-agent-skills/skills/<name>` 蒸馏到 `skills/onescience-primitives/assets/`。
- 把第三方科研包、CLI、SDK、数据库、服务、数据集、输出格式或工作流经验注册为 OneScience primitive。
- 评估一个外部 agent skill 应落地为 primitive、expert、executor，还是拆成多个对象。
- 为已有 primitive 补齐 `primitive_id`、provider、provenance、requirements、contracts 或依赖关系。

不要用本技能执行真实科研分析、训练、推理、HPC 提交、报告生成或代码重构。这些任务应交给对应的 executor。

## 输入格式

```yaml
primitive_distillation_request:
  source:
    kind: agent_skill | upstream_docs | third_party_tool | database | service | dataset | output_format | workflow
    location: <source path, repo locator, URL, or supplied text>
    name: <source capability name>
  target:
    domain: <bio | cfd | climate | matchem | general>
    category: <tools | hpc_software | databases | datasets | services | output-format | workflow-planning | application | models | components | datapipes | contracts | visualization | training>
    primitive_name: <lower_snake_case or existing primitive directory name>
  options:
    distillation_status: resource_only | resource_with_execution_assets | propose_expert | propose_executor | split
    copy_knowledge_references: true
    copy_execution_assets: false
    update_consumers: true
```

缺少 `target` 时，先根据来源内容给出保守分类建议；能稳定判断时直接创建 resource 级 primitive 草案，不能稳定判断时返回需要用户确认的候选分类。

## 工作流程

目标 category 和 `metadata.type` 沿用 [Primitives 类别词表](../onescience-primitives/SKILL.md#primitive-unification-scope)，资产形态按下文及对应类别的模板选择。

1. **Inventory**
   - 读取来源 `SKILL.md`、frontmatter、`When to use`、workflow、examples、references manifest、scripts manifest 和 assets manifest。
   - 只在确实需要蒸馏执行资产时检查脚本和模板内容；默认不复制脚本。

2. **Classify**
   - HPC 科研软件及其专用工具，且卡片以软件能力、集群执行和结果检查为核心 -> `hpc_software`（`metadata.type: hpc_software`）。
   - 通用第三方包、CLI、SDK、实验室工具 -> `tools`。
   - 数据库、知识库、API 数据源 -> `databases`。
   - 数据集、benchmark、标准样本集 -> `datasets`。
   - 云平台、远程计算、实验接口 -> `services`。
   - docx、pdf、pptx、表格、图件等交付形态 -> `output-format`。
   - 可复用路线、决策树、fallback -> `workflow-planning`。
   - 面向任务的工具组合和模板集合 -> `application`。
   - 输入输出 schema、handoff、验证规则 -> `contracts`。

3. **Distill**
   - frontmatter `description` -> `metadata.description` 与检索 tags；沿用目标卡元数据契约，不从来源擅增字段。
   - 按目标形态将内容融入 `knowledge.md` 的现有模块，或按下列职责分配到四文件；`When to use` 和 workflow -> `workflow_planning.md`。
   - API、依赖、输入输出、环境要求和限制 -> `spec.md`。
   - 安装、命令、常见失败和操作边界 -> `usage.md`。
   - `hpc_software` 使用专用四文件模板，不直接套用通用物化脚本的草稿。`spec.md` 说明科研问题、方法选择、输入输出与结果适用边界；`usage.md` 保留 `prepare_inputs`、`launch`、`cluster_execution`、`result_inspection`、`troubleshooting`。在 `result_inspection` 下写明 `result_location`、`artifacts_to_inspect`、`completion_checks`，区分作业状态与产物是否正常。
   - HPC 软件的包版本与布局、依赖与环境、输入暂存、集群执行、结果证据和重跑限制必须在本卡四文件正文自足，不得只放在 `references/` 或依赖其他卡片。参考资料可留作来源和补充。获准迁入的运行脚本及其 Python 依赖放在本卡 `scripts/`，通过本卡 `spec.md` 的白名单声明。不把 Slurm 提交辅助代码单独当作 HPC 软件建卡。
   - 允许扩展元数据的卡可选择性写入 `references/`，用既有 `knowledge_assets` 登记来源、用途、媒体类型和 SHA-256。固定九字段的单文档卡将必要知识与来源融入正文，附件沿用目标卡的既有契约。
   - scripts/assets -> 只有在 `copy_execution_assets: true` 且用户确认后，才进入 `execution_assets` 白名单；其余脚本只记录为迁移候选。

4. **Normalize**
   - 生成稳定 `primitive_id`: `<domain>.<category>.<primitive_name>`。
   - 目录固定为 `skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/`。
   - `primitive_name` 必须能看出这张原语讲什么（工具名/模型名/服务名等）：禁止哈希 id（`it-01684b6f`、`tk-bio-9a8b7c6d`）、裸占位词（`card`、`tool`、`component`）、纯编号（`s001`、`20260910`）；上游技能名本身无语义时，补上对象或能力词（如 `mesh-graph-solver-fusible` 而不是 `component3`）。
   - 写盘前自检：`python validate_knowledge.py --names-only --quiet` 必须 `RESULT: PASS`（不限领域、不限 category）。
   - 来源按目标卡形态记录：已有扩展元数据沿用 provider/provenance；九字段卡用 `src:` tags 与正文来源模块，不新增元数据字段或长期 bridge。
   - 新卡 `metadata.domain` 使用目录 domain；旧值兼容沿用已有字段或语义 tags，不为本次更新擅增元数据字段。

5. **Write Primitive**
   - 沿用原语支持的两种形态：`metadata.json` + `knowledge.md`，或 metadata + spec/usage/workflow_planning 四文件；更新时保持既有形态与一级、二级标题，新增知识融入对应模块，不追加独立“适配”章节。
   - JSON 必须是 UTF-8、可解析、无注释、无绝对本地路径、无密钥。
   - markdown 文件只写可操作事实、边界和契约；不要复制大段上游文档。

6. **Connect Consumers**
   - 消费关系沿用目标契约：九字段卡使用 `tags` 中可解析的资源边；已有扩展形态可沿用 `primitive_dependencies`，不新增未约定字段。
   - 在消费者 `spec.md` 或 `workflow_planning.md` 中引用 `primitive_id`，说明角色和边界。
   - 消费者仍应通过 `resource_retrieval_result.matched_resources[*].content` 使用内容，不得直接读取另一个 primitive 的资产文件。

7. **Return Result**
   - 返回本次生成或修改的 primitive 路径、分类理由、未复制资产、执行提升建议和后续补齐项。

## 原语不是只有四件套

训练知识按 [训练知识原语方案](../../docs/model-training-knowledge-plan.md) 手工归档。跨领域与领域主题使用固定九字段的 `metadata.json` 和模板化 `knowledge.md`。单模型沿用原有模型身份，按实际证据补 `training.md` 或 `optimization.md`。具体版本、许可及证据位置沿用 [Primitives 资产细则](../onescience-primitives/references/asset_materialization.md)。

单文档与四文件形态二选一；四文件形态包含 `metadata.json`、`spec.md`、`usage.md`、`workflow_planning.md`，不是文件数量上限。

完整 primitive 还可以再带三层扩展：

- `references/`：只读知识补充，应该登记到 `metadata.json.knowledge_assets`
- `scripts/`：只有在白名单、hash、边界和许可证都审过以后，才作为 execution assets 进入
- consumer 依赖：`primitive_dependencies`、`provider`、`provenance`、`contracts`

更完整的 bundle 边界、蒸馏流水线和晋级规则见 `references/primitive_bundle_and_flow.md`。

## 全量覆盖与智能代码迁移

全量整合不是把源仓库的 163 个 `SKILL.md` 目录逐个复制到 `assets/`，而是为每个源技能建立可审计的迁移记录，并根据证据拆分为一个或多个 primitive、executor 或 expert 候选。

使用随附的只读盘点器生成候选清单：

```bash
python skills/onescience-primitive-distiller/scripts/build_skill_migration_manifest.py \
  --source-root <scientific-agent-skills-repo> \
  --target-root <oneskills-dev-repo> \
  --output <migration-manifest.json> \
  --markdown-output <migration-summary.md>
```

使用完整流水线先盘点、再按内置或外部 plan 物化 primitive：

```bash
python skills/onescience-primitive-distiller/scripts/distill_skill_batch.py \
  --source-root <scientific-agent-skills-repo> \
  --target-root <oneskills-dev-repo> \
  --plan-file skills/onescience-primitive-distiller/assets/materialize_plan.example.json \
  --force
```

只需要物化已盘点的候选时，可直接使用 `materialize_skill_primitives.py`；默认使用脚本内置迁移计划，也可以通过 `--plan-file` 指向 JSON plan。plan 模板见 `assets/materialize_plan.example.json`。

盘点器只读取源文件，不导入包、不执行脚本、不复制代码。它输出以下证据：

分层 Git 仓库使用 `--source-layout git-tree`，现有平铺仓库使用默认的 `flat`。特定来源的盘点见[迁移参考](references/primitive_bundle_and_flow.md#orchestra-固定提交盘点)。

- `explicit_provenance`：目标原语通过 `source.distilled_from` 明确指向源技能。
- `heuristic_name_match` / `heuristic_alias_match`：仅作为人工复核候选，不能视为完成整合。
- `uncovered`：没有目标原语映射，需要进入后续批次。
- 知识通道：触发范围、工作流、接口、验证与限制、示例、references。
- 代码证据：文件类型、大小、SHA-256、接口信号、安装信号和风险信号。

### 知识整合矩阵

| 源技能内容 | 目标落点 | 要求 |
| --- | --- | --- |
| frontmatter `description` / tags | `metadata.json` | 保留触发词、能力边界和来源 |
| `When to use` / workflow / examples | `workflow_planning.md` | 转换为适用时机、决策步骤、fallback 和 handoff |
| API、依赖、输入输出、环境 | `spec.md` | 写成结构化边界，不复制无关背景 |
| 安装、命令、常见失败 | `usage.md` | 保留可操作示例和版本限制 |
| `references/` | primitive references 或拆分后的 companion primitive | 按主题保留，避免把长文档全部塞入 `SKILL.md` |
| scripts / assets 中的接口说明 | `spec.md` + `execution_assets` | 先记录候选，再经过执行化门禁 |

### 代码迁移分层

1. `resource_only`：仅迁移知识；代码依赖不稳定、风险过高、没有清晰输入输出或属于示例代码时使用。
2. `resource_with_execution_assets`：代码具有可复用价值，但仍需要显式白名单、许可证、依赖和运行边界审查。
3. `propose_executor`：代码具备稳定 CLI/API、明确输入输出、可诊断失败模式和可重复验证证据；这里只生成候选，不自动升级。
4. `split_primitives`：一个源技能同时包含工具、数据库、工作流、输出格式或多个任务链时，拆成多个 primitive，并通过依赖关系连接。
5. `propose_expert`：核心价值是领域判断、取舍、fallback 和结果解释，而不是固定脚本执行。

执行资产只有同时满足以下条件才允许物化：来源和许可证明确、文件路径在 primitive 目录内、依赖可声明、无未审查密钥或私有 URL、无隐式破坏性操作、SHA-256 已登记、输入输出契约已写入 `spec.md`，并通过隔离环境的最小运行检查。未满足条件的代码仍可作为知识证据，但不得进入 `execution_assets`。

## Primitive 资产包规范

```text
skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/
  metadata.json
  spec.md
  usage.md
  workflow_planning.md
  references/              # optional knowledge companions declared in metadata
  scripts/                 # optional, only when execution_assets is whitelisted
```

`metadata.json` 推荐字段：

```json
{
  "name": "scanpy",
  "primitive_id": "bio.tools.scanpy",
  "type": "tool",
  "domain": "bio",
  "category": "tools",
  "version": "1.0.0",
  "visibility": "public",
  "provider_kind": "third_party_open_source",
  "provider_name": "scverse",
  "source": {
    "distilled_from": "scientific-agent-skills/skills/scanpy",
    "distillation_status": "resource_only",
    "copied_execution_assets": false
  },
  "knowledge_assets": [],
  "description": "...",
  "tags": [],
  "capabilities": [],
  "requirements": [],
  "contracts": {
    "resource_output": "resource_retrieval_result",
    "execution_asset_policy": "none"
  }
}
```

## 提升规则

- **resource_only**：默认选择。适合第三方工具说明、数据库说明、数据集说明、输出格式、工作流经验和操作约束。
- **resource_with_execution_assets**：仅当脚本/模板是必要交付物、来源可信、路径可控、hash 已登记且用户明确要求复制时使用。
- **独立知识集合**：知识具有独立主题与检索范围时建立资源技能，包括任务规划知识；可由现有原语承载的内容仍优先合并。
- **propose_expert**：先把重合规划职责适配到现有专家；剥离后仍有独立的当前任务规划职责时才新增，不能仅因知识含取舍或判断就提升为专家。
- **propose_executor**：具体功能先复用已有 executor；只有职责确实缺失且输入输出、运行环境与验收明确时才新增。用户限定训练时只适配直接影响训练闭环的知识与功能。
- **split**：当一个来源 skill 同时包含工具、数据库、工作流和脚本模板时，拆成多个 primitives；不要塞进一个过宽的对象。

## 硬约束

- 不得把 `scientific-agent-skills/skills/` 整目录复制到 `onescience-primitives/assets/`。
- 不得把 bridge 当目标架构；bridge 只允许作为迁移期兼容层。
- 不得为了接入某个第三方工具修改 orchestrator 的领域硬编码。
- 不得默认继承来源 skill 的脚本执行能力；脚本必须经过白名单、hash 和边界审查。
- 不得把第三方来源写成 OneScience 自有能力；必须保留 provider 和 provenance。
- 不得在 primitive 中写入 API key、私有 URL、绝对本地路径或未授权数据。

## 输出格式

```yaml
primitive_distillation_result:
  status: success | partial | blocked
  generated_assets:
    - skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/metadata.json
    - skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/spec.md
    - skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/usage.md
    - skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/workflow_planning.md
    - skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/references/  # optional
    - skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/scripts/      # optional, only after review
  classification:
    primitive_id: <domain.category.name>
    target_type: resource_only | resource_with_execution_assets | propose_expert | propose_executor | split
    reason: <one or two sentences>
  provenance:
    distilled_from: <source locator>
    copied_execution_assets: true | false
  consumer_updates:
    - <updated existing primitive or none>
  followups:
    - <missing evidence, execution promotion candidate, or validation need>
```

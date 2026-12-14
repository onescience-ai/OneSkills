# 科研报告：证据编译与终稿

消费 [step_handoff](../../onescience-orchestrator/references/execution_handoff_contract.md)。通过资源绑定取得 `research_claim_evidence`。只读取本步骤授权的产物；聊天、预测或配置预期不是观测。保留问题、意图来源、冻结协议、各路线、对照、结果与不确定性，以及失败、转向和局限。图表和统计引用已验收的产物，不重新分析、复评或训练。

## 编译证据包

将 `step_handoff.inputs.evidence_request` 序列化为 JSON，使用 `inputs.artifact_root` 和 `inputs.output_dir` 运行 `python scripts/compile_evidence.py --request <json> --artifact-root <approved-root> --output-dir <new-directory>`。输出目录必须尚不存在。默认只交 `claim_evidence.json` 和 `evidence_index.json`；需要人读草稿时加 `--draft-report`，需导出文件清单时加 `--manifest`。当前要求的文件齐备时，以 `success`、`result_identity=not_a_result` 和逐文件 SHA256 返回正式回执。主张证据不足记录为 `insufficient`，不阻断证据包交付；文件交付不齐才返回 `partial`，无可交付产物则返回实际失败或阻断。主张状态及可选草稿始终待审，只有请求审查或终稿时才由编排器安排独立审查。

| 键 | 语义 |
| --- | --- |
| `question`, `decisions[]`, `limitations[]` | 科研问题、根据已授权记录整理的决策与局限。决策保留来源、探索/确认阶段、失败/转向及理由；不保存原始对话。 |
| `artifacts[]` | `id`, `kind`, 相对根的 `path`, `sha256`, 可选 `derived_from[]`。类型包括 `config`, `raw_result`, `analysis`, `figure`, `protocol`, `run_manifest`, `decision_record`。分析和图必须具备至少一个上游 ID。 |
| `runs[]` | `id`, `status`, `result_identity`, `protocol_id`, `split_id`, `split_role`, `data_id`, `code_id`, `environment_id`, `config_id`, `raw_result_id`。状态及身份来自实际执行回执。可另保留 checkpoint、成本、失败诊断和重复/种子。探索/确认使用 `exploration`/`confirmation`。 |
| `claims[]` | `id`, `statement`, `kind`（`exploratory`, `comparative`, `generalization`, `negative`），`candidate_run`, `baseline_run`, `artifact_ids[]`（统计、图或原始结果引用）。主张正文写明效应方向、范围和不确定性，不从下游文件名推断。 |

索引保留输入相对路径及指纹，不复制源文件；原始产物留在授权根。循环、重复 ID、路径逃逸是输入错误；路径缺失或散列不符标为证据不足。结构充分只标为 `pending_review`。数据 split 不重叠、候选实际效应、对照有无混杂等由独立审查判定。没有真实结果时使用空 `claims` 和明确的 `limitations`。报告草案不得直接冠以已验证结论。

诊断驱动任务将诊断文件作为已有 `analysis`、训练改造依据作为 `decision_record`、实际配置作为 `config` 登记，按 `derived_from` 和主张引用关联首轮观测、解释、次轮差异及独立结果，不新增编译脚本尚不支持的顶层协议。方法优势主张还需两臂冻结方案、失败/停止记录及成本证据；缺独立确认只保留探索结论。编译器的指纹检查不证明诊断改变了训练，语义由独立审查核实。

## 可复现性说明（按需）

在需要说明的运行上填写 `runs[].reproducibility`；需要列出缺口但无可核实条目时传 `{}`。旧请求不含此字段则报告保持原样。接受 `code_revision`、`effective_config`、`data_split`、`seed`、`environment`、`compute`、`checkpoint`。每项可填写：

- `value`、`artifact_id`：可披露的简短事实和同一运行中支持该事实的已登记产物 ID，例如实际运行清单、切分清单、环境锁文件。不把计划值、默认值或另一运行的记录写成实测。
- `availability`、`availability_artifact_id`：`public`、`restricted` 或 `not_archived`，和独立支持该状态的已登记凭证 ID，例如发布回执、访问限制说明或归档清单。文件仅在本地可读不代表公开；缺凭证则不填。描述中不包含凭据、受限内容或无权披露的路径。

编译器只保留指纹核验通过的引用及对应内容；未提供的字段列为缺失，已提供但证据不能核对的值或可用性列为未核实。终稿复核说明项的引用指纹，发生变化时降级对应项。指纹只验证所绑定文件，语义和实际运行归属须由调用方回查，说明不等于独立复现，也不影响科研主张的判据。

## 生成终稿

在新的终稿输出目录中使用交接中已验收的证据包、索引、独立审查产物和实际派发绑定，运行 `python scripts/finalize_report.py <package> --review <review> --evidence-index <index> --artifact-root <approved-root> --workspace <project> --task-id <task_id> --final-report <new-report.md>`。默认生成报告与同名 `<stem>.outcome.json`，后者是唯一结构化主张分类结果，包含输入包/索引/审查指纹、`scientific_criteria_met` 和有内容的 `confirmed_ids`、`exploratory_ids`、`withheld`、`unmet_required_claim_ids`。可用 `--outcome <new-file>` 定位该结果；`--manifest <new-file>` 只在需要打包清单时使用。输出文件均须未存在。脚本回执只给状态和各产物路径/指纹，不重复展开主张列表；编排器读取结果文件，按现有逐主张门禁投影必要的科学判定，不能把脚本成功当科研通过。终稿仍为 `not_a_result`。报告保留失败、有效负结果和局限；只有同一冻结确认协议与独立审查共同支持的主张可列为关键发现。补对照或限缩建议交回编排器组织专业判断，不自行调用专家或执行新试验。缺少 Report Generator 的实际编译回执或独立审查绑定时保留待审草稿，按[编排规则](../../onescience-orchestrator/references/research_campaign.md)续接，不改写历史回执。

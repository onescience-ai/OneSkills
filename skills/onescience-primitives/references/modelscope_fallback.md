# 魔搭 OneScience 仓库知识兜底

本地 `knowledge_gap=true` 后使用；仍保留本地命中结果与缺口记录。只读取模型/数据集知识，权重和数据文件的物化由 `onescience-resource-fetch` 负责。

## 路由与候选核验

根据本次缺失的知识分类，不机械按整句中的「训练」「数据」分词：

| 缺失知识 | repo_type |
| --- | --- |
| 模型架构、输入输出、训练/优化/推理/安装说明 | model |
| 数据集字段、形状、样本量、划分、许可证、加载说明 | dataset |
| 模型与数据两类说明均缺 | 两类分别查询 |
| 理论、科学参数、实验依据等 | 现有 onescience-online-knowledge |

例如「训练和优化某具名模型」先查该模型的 README，再核对其中明确指定的数据集；「某数据集的字段」优先查 dataset。命中本地通用训练卡但缺具名模型说明时仍属知识缺口；不能用通用卡跳过模型知识兜底。调用方请求下载权重/训练数据属于 provision，转资源物化技能。

本轮身份、任务目录和交接字段遵循 [共同门禁协议](knowledge_fallback_protocol.md)。OpenCode 使用 primitives 工具输出附带的 `session_id/retrieval_id`；其他宿主生成唯一 ID（retrieval_id 为字母数字、`_`、`-`，至多 80 字符）。调用通过 `--request-id/--session-id/--gap-id` 关联本轮具体知识请求。下文 `<skill_dir>` 是本次实际加载技能的绝对目录，`<evidence_dir>` 是任务允许的产物目录；用户限定 `test/` 时首次写 `test/.onescience/gaps.jsonl` 绑定任务根，并将证据保存于 `test/.onescience/modelscope-knowledge/`。不得写回技能目录。

```bash
python3 <skill_dir>/scripts/modelscope_knowledge.py search --repo-type model --query MARIO --request-id <retrieval_id> --session-id <session_id> --gap-id <知识ID> --output-dir <evidence_dir>
python3 <skill_dir>/scripts/modelscope_knowledge.py readme --repo-type model --repo-id OneScience/MARIO --request-id <retrieval_id> --session-id <session_id> --gap-id <知识ID> --output-dir <evidence_dir>
```

第二条仅在第一条确认真实仓库 ID 或用户已明确给出完整 ID 时执行；不要把示例中的仓库名当作存在性证据。`search` 返回 `id/display_name/description/tags/tasks`，按需求语义选择少量候选读取 README，不凭排名自动选定。

官方 `search` 参数主要按名称/作者子字符串匹配，不搜 README，也不是语义搜索。先尝试具名实体、英文名和别名；关键词无命中时，可分页扫描命名空间元信息后本地排序：

```bash
python3 <skill_dir>/scripts/modelscope_knowledge.py search --repo-type model --query "weather precipitation" --catalog --request-id <retrieval_id> --session-id <session_id> --gap-id <知识ID> --output-dir <evidence_dir>
```

`--catalog` 用描述和标签等做词项排序，仍需技能语义判断。`search_complete=false` 表示分页上限、重复页或请求失败导致结果不完整，不得宣称仓库不存在。默认每页 50、最多 20 页，可用 `--max-pages` 调至 60（官方限制 page_number × page_size ≤ 3000）；`--limit` 默认返回 8 条候选，`candidates_truncated=true` 仅表示候选输出截断，可调大后重查。

关联数据集优先使用 `related_datasets`（从模型正文明确的魔搭数据集 URL 和 `--dataset` 提取），并核对正文上下文，不假设与模型同名。正文、下载命令、仓库标识互相矛盾时，分别核验目标仓库的任务、字段、数据形状与模型要求，记录冲突及选择依据；不能直接采用示例命令。若 README 只提自然语言数据集名或正文中的仓库 ID，再按 dataset 搜索核验。仅在需求包含数据知识时继续读取相关数据集 README。

## 返回值与覆盖判断

`readme` 返回完整正文、canonical `source_url`、获取时间、平台 request_id、SHA-256 和明确的数据集引用。`content` 默认同完整正文，可直接供上层资源契约消费；技能可按 content_request 另生成有出处的摘要，但不能丢失 content 字段或只返回路径。使用 `--output-dir` 后原样保存 `README.md` 和 `readme_result.json`；正文不截断。输出目录包含 request_id、repo_type、repo_id，避免模型/数据集同名及不同召回互相覆盖。

| status | 含义与后续 |
| --- | --- |
| found | 候选或 README 已获取；仍需核验相关性与问题覆盖 |
| not_found | 本次查询/明确 ID 无结果，不等于所有别名均不存在 |
| partial | 搜索不完整，保留候选并报告限制 |
| readme_missing | 仓库存在，README 为空 |
| auth_required | 401/403，报告访问限制，可使用环境变量 MODELSCOPE_API_TOKEN；不打印凭证 |
| unavailable | 网络、限流、无效响应等，不作为不存在证据 |

预期未命中和网络/鉴权失败以 JSON 返回、退出码 0；指定 `--output-dir` 时成功和预期失败均落盘同类操作回执，便于继续在线兜底；无效参数退出码 2，不作为有效尝试。回执保留 operation、OneScience namespace、身份、知识 ID、目标及时间。超时默认 15 秒，可用 `--timeout` 设置；网络/429/5xx 最多尝试两次，不循环重试。

默认 `--transport auto` 使用 Python urllib；Python 套接字受限或其证书库校验失败时，尝试 curl 传输（仍验证 TLS），再由 Python 解析同一官方接口响应。可显式选 `--transport urllib|curl`；curl 不可用或网络仍受限时报告 unavailable。两者均遵守宿主权限要求，不能用切换传输规避被拒绝的网络授权；整个进程树被限制联网时仍需宿主授权。token 通过 curl stdin 配置传递，不出现在命令行或输出中。

读取正文后列出已支持和缺失的请求项：模型介绍不能自动回答输入形状或训练配置；README 中的安装/训练命令属于文档证据，不在召回阶段执行。只有全部需求有支持时 `fallback_resolution=resolved, remaining_gaps=[]`；部分覆盖为 partial，无覆盖为 unresolved，后两者交在线查证补剩余部分。404/离线仍允许其余任务继续，但不虚报训练或研究结果。

证据以 `online_evidence.repository_docs[]` 返回，content 按请求提供真实内容，保留 `repo_type/repo_id/source_url/retrieved_at/readme_sha256/receipt_path/readme_path/verified_online/evidence_level`。不要创建虚构 assets 路径；README 效果声明不是本轮实验证据。论文/结构的门禁适用于实际检索的相应通道，不给仓库文档伪造 DOI 或 domain_match。

完成后在任务工作区 `.onescience/gaps.jsonl` 追加本轮记录。若用户要求所有产物进入 `test/`，将 `test/` 作为任务工作目录，状态与证据均位于其中，并使用技能的绝对路径：

```json
{"ts":"<当前 UTC ISO 时间>","session_id":"<session_id>","retrieval_id":"<retrieval_id>","knowledge_gap":true,"knowledge_requests":[{"id":"model_usage","kind":"model","entity":"<目标模型>","question":"<具体用法需求>"}],"online_fallback":"modelscope","fallback_resolution":"resolved","remaining_gaps":[],"repository_receipts":["<本轮搜索回执>","<本轮readme_result.json绝对路径>"],"online_receipts":[],"coverage":{"model_usage":{"receipt_path":"<本轮readme_result.json绝对路径>","excerpt":"<支持该需求的连续正文摘录>"}},"suggested_fill":"已触发魔搭 README 兜底"}
```

保留 step 10 其余上下文字段；先获取并读取正文，再写完整完成快照。OpenCode Gate B 检查实际调用轨迹、本轮 ID、目标、时间、真实回执、正文 hash 和逐项覆盖摘录；search 命中、缺失正文、partial、旧回执均不作为完成。搜索无候选/网络失败等真实回执只允许进入剩余在线查证，不代表缺口已填。不能将 knowledge_gap 改 false 或仅加载在线技能来绕过门禁。用宿主文件工具追加状态；该例外不放行其他执行产物。

检查终稿引用时，将 `<evidence_dir>` 通过现有 `check_provenance.py --extra-workdir` 纳入证据；工具生成的 `readme_result.json` 可自动发现。它只能证明标识符见于仓库正文，不能证明已阅读全文或复现结果。

## 官方依据

核对日期：2026-12-04。

- [站点开放入口](https://www.modelscope.cn/docs/open-platform/site-entry)：结构化查询使用公开 OpenAPI；资源详情 URL 加 `.md` 可读 Markdown。
- [OpenAPI 规范](https://www.modelscope.cn/.well-known/openapi.json)：基址 `https://modelscope.cn/openapi/v1`；`GET /models`、`GET /datasets` 支持 owner、search、page_number、page_size；详情为 `GET /{models|datasets}/{owner}/{repo_name}`。脚本使用同站 www 域名，实测两类详情均返回 `data.readme`。
- [模型下载](https://www.modelscope.cn/docs/models/download)、[数据集下载](https://www.modelscope.cn/docs/datasets/download)：SDK/CLI 支持单文件获取；本脚本只读详情接口中的 README，不调用 snapshot_download、不获取权重/数据文件。

公开仓库已实测可匿名读取；规范声明 Bearer Token，遇访问限制单独报告，不将鉴权失败当成无资源。

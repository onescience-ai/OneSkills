# 知识检索与交接

由 primitives 完成 `assets → 魔搭 OneScience → onescience-online-knowledge`。在各层按原问题逐项判断覆盖，上一层查完后只为仍缺的项调用下一层。

## 本地覆盖与魔搭

完成本地检索后立即调用原语脚本。OpenCode 使用技能工具输出的 `session_id/retrieval_id`。其他宿主为每次检索分配唯一 ID。`root` 是已授权的任务产物目录，其路径必须存在。将下面的 JSON 作为单个参数传给脚本。

```sh
python3 <primitives>/scripts/modelscope_knowledge.py recall --knowledge-context '<上下文 JSON>'
```

```json
{
  "root": "/absolute/task/root",
  "session_id": "current-session",
  "retrieval_id": "current-recall",
  "knowledge_gap": true,
  "knowledge_requests": [
    {"id": "mrms_fields", "kind": "dataset", "entity": "MRMS", "question": "MRMS 数据包含哪些字段？"}
  ],
  "remaining_gaps": ["mrms_fields"]
}
```

`knowledge_requests` 仅登记本地未覆盖项，首次 `remaining_gaps` 包含这些 ID。全部本地覆盖时传 `knowledge_gap=false`。脚本会为每项实际查询 OneScience，并获取搜索返回仓库的 README。模型用 `model`，数据集用 `dataset`，纯科学问题用 `science`（查模型和数据集目录）。已知真实仓库可附 `repo_id`，其他已知名称可附 `aliases`。搜索无命中、README 无正文或网络失败都保留工具回执。

## 审核覆盖与在线检索

读取返回的 `context.repository_receipts` 和 README 原文。对确实回答问题的项登记 `coverage[id] = {receipt_path, excerpt}`，摘录须来自对应回执正文，再从 `remaining_gaps` 移除该 ID。其余项保持原范围和身份。前两层全部覆盖时直接调用 `finish`，只有仍有缺口才实际调起 `onescience-online-knowledge`。

```sh
python3 <primitives>/scripts/modelscope_knowledge.py continue --knowledge-context '<更新后的上下文 JSON>'
python3 <primitives>/scripts/modelscope_knowledge.py finish --knowledge-context '<核对覆盖后的上下文 JSON>'
```

`continue` 调用在线技能的现有检索脚本。默认查文献，已明确为结构时在知识项登记 `online_channel=structure` 与待核查化学式，软件参数用 `online_channel=parameter` 与 `calculation`。返回的 `context.online_receipts` 保存实际结果，重复调用复用已登记的尝试。按在线正文核对覆盖后执行 `finish`。需要受支持的补查时，在相同会话和任务范围内调用对应脚本，传入 `--knowledge-context`、`--gap-id` 和 `--workdir`，参数查证另加 `--live`。合并返回的 `onescience_receipt` 再验收。

上下文仅随本次调用或现有步骤交接传递。保留原始回执；恢复时优先使用仍能核验且匹配本轮的回执和上下文。失去本轮可信上下文时重新执行无法确认的检索。最终交接给编排器的是证据、覆盖项与剩余项。任务台账可持续更新，作业只检查自身依赖。证据仍不足时如实标注限制；先验、搜索标题和未命中回执均不能充当覆盖摘录。

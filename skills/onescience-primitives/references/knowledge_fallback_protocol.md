# 在线兜底门禁与交接协议

用于 primitives step 10/11、orchestrator 3.6/硬路由兜底 2，以及 online-knowledge/live-literature 的启动与执行验收。共同校验器是 primitives 的 `scripts/knowledge_fallback_gate.py`；OpenCode 插件和 online-knowledge 三个检索脚本复用它。

## 本轮身份和任务目录

OpenCode 调用 primitives 后，技能工具输出附带本轮 `session_id`、`retrieval_id`。照用这些值，不自行替换。其他宿主自行生成本次会话和召回的唯一 ID。

首次用宿主 `write` 工具写 `<task_root>/.onescience/gaps.jsonl`，OpenCode 据此绑定本轮任务目录。用户限定 `test/` 时，首次写 `test/.onescience/gaps.jsonl`，所有证据均保存至 `test/` 内；仅在 shell 中 `cd test` 不会修改插件目录。使用技能脚本的真实绝对路径，命令中的产物路径也建议用绝对路径。

每次追加完整状态快照，保留本轮身份、最初知识请求及已有证据；其他会话的行不参与本轮判定。不能把已确认的 `knowledge_gap=true` 改为 false，也不能删除或改类最初知识请求来绕过魔搭。

```json
{
  "ts": "<当前 UTC ISO 时间>",
  "session_id": "<宿主 session_id>",
  "retrieval_id": "<宿主 retrieval_id>",
  "knowledge_gap": true,
  "knowledge_requests": [
    {"id": "model_usage", "kind": "model", "entity": "ShockCast", "question": "ShockCast 的输入输出与训练用法", "aliases": []}
  ],
  "online_fallback": "modelscope",
  "fallback_resolution": "unresolved",
  "remaining_gaps": ["model_usage"],
  "repository_receipts": [],
  "online_receipts": [],
  "coverage": {}
}
```

`knowledge_requests[].kind` 根据**缺失知识**识别，不使用整句 task_intent 替代：模型用法/架构/训练说明为 model，数据集字段/划分/加载为 dataset，理论/实验依据等为 science。两类说明都缺时分别登记。`id` 稳定且唯一；`question` 写具体需求；`aliases` 可登记已知名称别名；已知真实仓库 ID 可另写 `repo_id`。不要将上述 ShockCast 示例当成仓库存在性证据。

## 通道准入

- 含 model/dataset 缺口：`modelscope` → 完整覆盖后返回，或 `modelscope_then_online_knowledge` 补剩余缺口；不能回退，也不能切换为直接 `online_knowledge`。
- 只有 science 缺口：直接 `online_knowledge`，不要求魔搭回执。
- `remaining_gaps` 使用未覆盖的知识请求 ID；在线脚本的 `--gap-id` 只能选择其中的 ID。需分开处理的问题应在首次召回时拆为不同 ID。

魔搭调用必须实际执行，携带本轮身份和知识 ID，并保存回执：

```bash
python3 <primitives_dir>/scripts/modelscope_knowledge.py search --repo-type model --query ShockCast --request-id <retrieval_id> --session-id <session_id> --gap-id model_usage --output-dir <task_root>/.onescience/modelscope
python3 <primitives_dir>/scripts/modelscope_knowledge.py readme --repo-type model --repo-id <搜索核验后的真实OneScience仓库ID> --request-id <retrieval_id> --session-id <session_id> --gap-id model_usage --output-dir <task_root>/.onescience/modelscope
```

只接受 OneScience 命名空间。搜索有候选时，需语义核验并获取所选候选 README；search found 不能代替 README。无候选、搜索不完整、README 缺失、鉴权失败或网络不可用，接受脚本生成的对应尝试回执并保留限制，不要求虚构 README 文件；无效参数不算有效尝试。将本轮搜索和 README/失败回执路径都加入 `repository_receipts`。成功回执核对正文、原 README 文件与 SHA-256，失败回执核对状态及原因。

魔搭未覆盖时，追加 `partial|unresolved` 的完整状态快照，保留已覆盖项及具体 `remaining_gaps`，再调用 online-knowledge；live-literature 同样受此前置门禁约束。其他科学知识不需要魔搭回执。

## 在线脚本与执行放行

online-knowledge 采用现有 handoff/gaps 文件承载交接，不向 OpenCode 的 `skill` 工具虚构参数。加载技能仅代表读取了说明，**不解除执行门禁**。在本地缺口兜底中，包括 live-literature 所需检索，使用 online-knowledge 的检索脚本保存可校验回执：

```bash
python3 <online_dir>/scripts/lit_search.py "<仅针对剩余问题的检索词>" --gate-context <task_root>/.onescience/gaps.jsonl --request-id <retrieval_id> --session-id <session_id> --gap-id model_usage --workdir <task_root>/.onescience/online
```

`structure_fetch.py`、`param_lookup.py` 同样支持这些参数；受管理的参数查证需加 `--live`。多个剩余问题可重复 `--gap-id`。脚本先调用共同校验器，拒绝缺交接、缺魔搭凭证、已完全覆盖或请求 ID 超范围的查证；然后在唯一子目录生成原始结果及 `retrieval_receipt.json`，stdout 的 `onescience_receipt` 给出回执路径。将其加入 `online_receipts`。OpenCode 只接受本轮实际调用所输出的回执，文件被修改后失效。回执只能证明检索执行及内容来源，不能自动证明结论成立。

读完内容后为每个已覆盖请求登记：

```json
{"coverage":{"model_usage":{"receipt_path":"<对应工具回执的绝对路径>","excerpt":"<真实正文中的连续摘录>"}}}
```

仅 README/检索内容支持全部请求时，设 `fallback_resolution=resolved, remaining_gaps=[]`。共同校验器检查每个已覆盖 ID 对应的真实内容摘录；科学相关性、文献 exact/全文/数值和结构回验纪律仍须遵守，不能把 hash 校验当成语义覆盖。直接执行、技能 executor 和 task 委派都需通过 Gate B。

真实在线尝试后仍有缺口，可保留 `partial|unresolved` 和 `remaining_gaps`，设置 `degraded_execution=true`，并用 `degradation_note` 明确记录允许继续的工作及证据限制。只有剩余 ID 均有真实在线尝试回执才允许此降级；缺回执属于协议错误，须先纠正流程。离线或未命中不等于已覆盖，不得据此编造参数、数据或科学结论；证据不足的交付保持诚实 PARTIAL/BLOCKED。

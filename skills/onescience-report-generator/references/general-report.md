# 通用报告：内容组织与可执行导出

自然语言、已有文件和正式 handoff 都可作为输入。先提取现有材料，再由技能编辑正文与章节；脚本只是确定性渲染工具，不自动阅读任意格式文件并产生专业结论。简单文字报告可以直接编制并在回执登记；多表/多格式时使用内置脚本。

```sh
python scripts/render_report.py --request request.json --artifact-root <approved-root> --output-dir <new-directory>
```

请求示例（内容为接口示例，不是实验结果）：

正式编排按已绑定的交接保存请求和回执。报告生成仅更新报告交付结果，科研任务状态由编排器消费适用的科研与停止证据后更新。

```json
{
  "title": "任务运行汇总",
  "audience": "项目组",
  "scope": "本次已完成的任务及资料缺口",
  "formats": ["markdown", "html", "csv"],
  "sources": [{"id": "run", "path": "run_receipt.json", "label": "实际运行回执", "sha256": "实际文件散列", "attach": true}],
  "sections": [{"title": "执行情况", "text": "根据实际回执填写，不补造耗时。", "source_ids": ["run"]}],
  "tables": [{"id": "status", "title": "任务状态", "columns": ["任务", "状态"], "rows": [["本次任务", "按实际回执填写"]], "source_ids": ["run"]}],
  "figures": [],
  "limitations": ["未提供的资源测量不在本报告中估算。"]
}
```

- `title` 必需，`formats` 默认 `markdown`；支持 `markdown|html|csv`。CSV 是表格导出，必须有至少一张已提供表，不自动从正文抽取或计算。正文、表格单元格均按纯文本处理，HTML 转义。保留浮点字符串的原有精度时以字符串输入，不作单位换算/排序/汇总。
- `sources[]` 的 ID 唯一，`path` 必须在授权根内；提供预期 `sha256` 时必须匹配。默认必需，`required:false` 允许缺失或散列失配，但报告标明缺口并返回 `partial`。有意缺失的输入不可挂接成有效证据。没有文件的普通文字汇总可省略来源，不声称核验了其中事实。
- `sections[]`：`title`, `text`, 可选 `source_ids`。内容/结论由已有材料整理，脚本不做专业判断。
- `tables[]`：唯一 `id`, `title`, `columns`, 等宽 `rows`, 可选 `source_ids`。单位写在现有表头或内容中；不由渲染器猜测。CSV 使用 UTF-8，按原顺序与原值输出。
- `figures[]`：`source_id`, `caption`，只能引用已声明来源。PNG/JPEG/GIF/WEBP 可在 HTML 中内嵌为 data URI；Markdown 使用复制后的相对附件。其它格式作为文件附件，不能冒称已内嵌图。缺图仍列图注和缺口。
- `audience`, `scope`, `limitations[]` 为可选内容，按实际任务填写。源文件仅 `attach:true` 或被图引用时复制；附件采用索引文件名避免覆盖，原名记录在清单。普通 HTML 为离线静态报告，既有交互式 HTML 只作为附件链接，不能将任意源 HTML 当作可执行正文内联。

输出按请求生成 `report.md` / `report.html`、`table_001.csv` 等及必要附件。单份文件不强制另交清单；多个文件/附件自动附 `report_manifest.json`，单文件也需要清单时加 `--manifest`。

清单只保存 `schema_version`、文件的 `path/sha256`，以及存在时的来源引用和局限；不重复标题、格式、状态、结果身份、请求散列或固定审查标记。来源缺失/散列不匹配时明确标记，不当作有效证据。普通模式不提供科研接受判断；已审终稿走科研模式的实际证据核验。

脚本返回 `status` 与 `artifacts[{path,sha256}]`，缺资料时另有 `missing`。正式技能据此登记实际产物，按统一契约申报 `result_identity=not_a_result`，不再复制一整份 manifest 内容。成功生成的部分交付也可能返回 `partial`，不能只看进程退出码。

# 离线检索、目标定位与实时只读获取

## 定位知识库

在 OneSkills 源码检出中，规划在 `docs/model-training-knowledge-plan.md`，唯一维护的事实源在 `skills/onescience-primitives/assets/`。从安装版调用时仍显式传入用户要维护的源码库或资产副本，不把安装缓存当生产库。修改或新建卡之前取得与目标库对应的规划版本；缺模板时只给预览。以下以仓库根为当前目录；脚本在安装版中使用当前技能目录下的同名文件。

```bash
python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py locate \
  --assets skills/onescience-primitives/assets \
  --request '沉淀机器学习与深度学习共用的更新策略' --scope common \
  --topic training-strategy

python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py locate \
  --assets skills/onescience-primitives/assets \
  --request '总结流体领域通用训练策略，例如 FNO' --scope domain --domain cfd \
  --topic training-strategy --topic evaluation

python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py locate \
  --assets skills/onescience-primitives/assets \
  --request '补充 MACE 的训练入口和恢复方式' --scope model --model mace \
  --document training
```

`locate` 可识别 `general`、`bio`、`matchem`、`cfd`、`climate` 和现有模型目录名；读取历史模型元数据时将已知领域别名（例如 `meteorology`，以及位于 climate 目录的海洋模型 `oceanography`）规范化后与所在目录核对，不改元数据、不接受跨领域冲突。`Pangu-Weather` 是已登记 `climate/models/pangu` 的明确家族别名，衍生名称不自动匹配；复杂请求由智能体判断后用 `--scope` 等参数固定语义。跨领域的 `common` 落在 `general`，和 `domain` 共用 `task-data`、`model-design`、`training-strategy`、`training-experience`、`experiment-design`、`evaluation`、`optimization` 七个主题。单模型用 `--document` 选正文，默认 `training`，明确只查调优则为 `optimization`，完整训练知识可请求两份。`ready` 表示路径已解析，`exists: false` 不等同于授权创建；`unresolved` 不输出可写目标。版本条件须另行核对；模型别名和衍生权重不明确时不猜目录。

## 检索资料

先使用用户给的文件、论文缓存或仓库检出；没有时找工作区内明确约定的文献或项目目录，若仍无可用资料则列出所需的本地路径或快照。只传相关目录，不递归搜索整个主目录、凭据目录、环境或整个知识库。搜索工具不建持久索引、不跟随目录内部符号链接、不访问远程 URL，也不导入来源代码。

```bash
python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py search \
  --source /path/to/papers --source /path/to/github-checkout \
  --term 'rollout' --term 'teacher forcing' --term 'loss' --limit 12
```

按字面匹配（不区分大小写），多词命中排序靠前，短语可跨相邻的两行但不跨空行。结果给出文件、`line`、`end_line` 和候选片段；仅文件名命中不能作为主张证据。纯文本、Markdown、LaTeX、归档 HTML 和常见训练代码与配置可直接读取；PDF 优先使用本地 `pdftotext`，未安装时尝试已安装的 `pypdf`，最多读前 60 页，使用转换后的文本行号。扫描件、未配置提取器、页数超出范围或提取失败时，改用已获准的文本版本，不自动装工具。用 `files_scanned`、`files_read`、`skipped`、`scan_limit_reached` 和 `hits_truncated` 区分读取失败、扫描不全和展示截断。`no_hits` 只表示这批本地搜索未命中，不代表不存在该策略。用版本、入口名或配置键再次定向搜索。

对关键证据记录以下信息，供证据映射与维护报告审计；单模型将来源链接、精确版本和必要定位保存在独立的 `training.provenance.json`，知识 Markdown 不列来源模块：

| 来源 | 最小定位与核验 |
|---|---|
| 论文 | 题名、arXiv ID 和快照版本（若本地无法确认则标记）、对应公式/表格所比较的量或文字位置。只读摘要时不引用全文参数或结果表；同一论文多版本按论文身份去重。 |
| Git 工作树或归档 | 核对仓库身份、实际读取文件的路径、训练入口是否消费配置、是否与本地可用提交一致。若需验证固定版本，比较本地 `git show <commit>:<path>` 与手头内容；脏工作树、未提交文件或无 Git 归档按实际快照记录，不能冒充上游提交。不执行 checkout、fetch、submodule 或 Git LFS。 |
| 配置或日志 | 区分默认值、示例配置、有效运行配置和实验结果。证明收益须有匹配任务、数据划分、对照、预算和指标；配置存在不是运行证据。 |

来源可留已知公开的稳定引用，但不需联网验证。找不到正文、训练入口、配置继承或运行记录时，缩窄主张并报告相应未查证项。

证据核对后，按[逐条补丁与受控写入](merge-and-review.md#逐条补丁与受控写入)执行预览；需要落库时再用同一个计划及令牌申请应用。不要把搜索命中直接转成写入。

## 实时只读获取

`recall` 不需要论文或源码路径，只读取明确请求的现有 Markdown，不做任何写入。通用与领域用 `--topic` 精选，单模型用 `--document`。例如：

```bash
python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py recall \
  --assets skills/onescience-primitives/assets --scope common --topic training-strategy

python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py recall \
  --assets skills/onescience-primitives/assets --scope domain --domain cfd --topic evaluation

python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py recall \
  --assets skills/onescience-primitives/assets --scope model --model mace --document training
```

输出 `matched_resources`，每项包括 `path`、`name`、`type` 和原始 `content`。`missing` 记录缺失、不可读、为空或不覆盖指定版本的正文；部分命中仍返回已有正文，不用邻近主题、其他领域、模型规格或推理说明替代。未选主题时返回 `topic_required`，不读取全库。模型可用 `--version v0.3.13` 固定精确发布版本；没有发布版本的本地源码可用 `--version git:<40位完整提交>`，论文版本可用 `--version arxiv:2211.02556v1`，仅有正式发表版时可用 `--version doi:10.1038/s41586-023-06184-4`，并在维护报告记录实际读取正文的快照指纹。短提交、无修订号 arXiv ID 和 `latest` 不作为精确版本；不能为通过门限杜撰语义版本。新格式从模型目录 `training.provenance.json` 的 `documents` 中按正文相对路径读取 `versions`，并校验 `content_sha256`；记录过期时不能命中精确版本。只读兼容尚未迁移的旧正文显式版本声明，包括旧来源区、头部和肯定式「适用范围」；引用、示例代码或排除说明中的版本不算。版本命中只说明正文有该版本，不保证其涵盖用户指定的训练模式；交付前结合正文核对。通用和领域专项按 Primitives 已有规则按需读取。整个只读流程不联网、不生成替代正文、不入库。

## 单模型按需读取

单模型先读 training.md 的核心知识。`recall --section '训练策略/独立跨度监督训练'` 精确读取一个已有 H2/H3；`recall --reference references/training-recipes.md` 只读主文已经明确链接的模型内专项，可以再加 `--section` 选择专项知识点。不遍历 references，不接受 implementations、路径穿越、未链接文件或符号链接。适用版本在 `training.provenance.json` 中按主文或专项路径分别声明，正文不再含来源模块；普通来源链接、书目说明和其他知识段中的版本不构成覆盖。

单模型请求调优时优先读已有根 optimization.md；不存在时只回退到 training.md 明确链接且确实存在的 references/optimization.md，返回实际路径，不扫描其他专项，也不把未链接文件作为命中。

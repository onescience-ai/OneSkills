# 训练知识融合与验收

## 比对单位与决策

先为每条主张记下：目标路径／标题、技术问题、机制或参数、适用范围（模型或领域、版本、任务、数据、训练模式）、定位到的证据、支持边界、既有表述和拟处理动作。按机制和决策边界去重，论文标题、模型名、同义词或数值不同本身不表示新策略。先查对应知识点和已链接专项，再决定改哪一份，避免主文与专项互相矛盾。

| 动作 | 执行条件与改法 |
|---|---|
| `补充` | 同一机制已有条目，新增适用条件、实现差异、验证指标、成本、失败边界或独立证据时，插入原条目并保留正确内容。重复来源只做必要的来源去重，不改写正文。 |
| `新增策略` | 同一技术问题有能独立选择、机制或取舍真正不同的做法，在相同二级标题下加三级策略，并补选择依据。属于另一技术问题才使用规划中对应的其他二级标题或主题；不按论文、模型或版本另开领域卡。单模型只在对应字段补该模型确有的阶段、分支或版本差异，不添加其他模型的备选方案。 |
| `纠正` | 针对同一版本、任务、配置和指标能直接核对旧说法错误，最小替换错误句并保留可追溯引用；如旧观测真实但被错误泛化，只收窄结论，保留限定观测。报告原说法、纠正后的说法和证据，不抹掉负结果。 |
| `保留` | 知识已覆盖且证据没有实质增量；同一材料重跑通常应命中此动作。 |
| `暂缓` | 证据冲突且无法判断，或同范围反证缺失。无论论文多新都不能直接覆盖；仅报告缺口。若其实是版本、数据、指标或实现口径不同，分别标注条件并保留双方而非判错。 |

证据按主张选用：固定版本的入口及配置解释实现与默认行为，原论文或对照记录说明实验观察，摘要只支撑明确可见的有限事实。提炼出的迁移建议要与实测结论区分；未经检验的候选不写成普遍收益。

## 三类落盘

通用卡在 `general/training/<topic>/knowledge.md` 写总结综述，以主题为 H1、技术知识点为 H2、具体技术策略为 H3，最后为「参考来源」。模型设计采用规划第 3.5 节的初始知识维度，其他六个主题同理；允许按证据增加、合并、细化知识点，不再限制为固定流程标题。每个策略是可独立召回的原理、方法和适用性段落，不是操作命令；按内容自然解释变体、能力、优势与局限，只有证据充分时归纳实践经验和比较。不要只换标题而保留清单式正文，也不能靠增加字数冒充综述。正文和来源列表均使用有意义名称的链接，禁止数字引用标记。

复杂原理、公式、实现变体或成组研究结论可在本主题 `references/<strategy>.md` 展开。主文相关 H3 必须保留实质概要并相对链接专项，专项也按 H2 知识点、H3 策略组织，不另设元数据，不提前创建空文件。比较技术时区分数学形式、结构设计和高效实现，不把 FlashAttention 与线性注意力描述为同一种改法。区分可迁移原理、版本相关行为和实验观察；通用卡不重复领域特有配方。元数据仍为固定九字段、域 `general`、标签 `train:scope:common`。

领域卡以知识主题为一级标题、技术问题为二级标题、策略为三级标题。在一组备选后说明优先条件、验证指标和资源权衡；可组合的写清接口，没证据的不用凑齐。必要时留原理和概要在主文，再链接同一主题的 `references/<strategy>.md`。沿用主题标题词表和九字段元数据，只在正文发生实质变更时按规划更新版本、日期与必要描述；已有 `created_at` 保留。只纠错可升 patch，新增内容可升 minor，新卡从 `1.0.0` 起。

单模型按规划第 3.5.4 节写可扩展知识点 H2 与具体方法/参数/经验 H3。H1 后是训练知识概述，不列版本、仓库快照、证据类型等元信息；主文、调优正文和训练专项不设置「参考来源」或「证据来源」模块。来源、精确适用版本、证据定位和正文指纹写入同模型 `training.provenance.json`，维护过程放报告。知识段落不出现具名、行内或数字来源引用及裸来源 URL，允许链接本地模型知识和专项。方法的适用条件与技术限制融入对应知识段，不用来源信息清单替代。先盘点已有模型知识，结构与数据处理只链接复用。参数类优先表格，经验类区分论文实证、实际实验、源码分析与建议；过程性审计记录进入维护报告。

新增证据限模型官方论文和作者官方仓库，按请求配置 `source_policy: {"allowed_urls": ["https://arxiv.org/abs/<ID>v<修订>", "https://github.com/<作者>/<模型>/"]}`，不得用 OneScience 或第三方复现代替官方来源。允许按需增加同模型 `references/<topic>.md`，必须由主文相关 H3 链接，正文和专项均保留必要的技术适用条件，来源记录在 `training.provenance.json`；不建立 implementations 目录。旧 `optimization.md` 有内容时继续复用，不双写同一个调优知识。

## 验收

写前核对目标实际路径不越过资产根，预览涉及的旧句、拟修改和来源；只修改授权范围内的正文、主题卡元数据及必要的通用或领域专项。写后检查对象和版本、正文模板、引用的实际支撑范围、相对链接、同证据重跑无变化、以及项目现有的命名和格式检查。全库有无关既有错误时单独报告，不能顺手修复。目标库之外不落审计日志，除非请求另有约定。

## 逐条补丁与受控写入

在用户工作区或临时目录准备 JSON 计划。`target` 必须是一个确切落点：通用/领域填 `scope`、`domain`、`topic`；单模型填 `scope`、`domain`、`model`（登记目录名）、`document`。不同模型、主题和知识粒度分开提交。以下用本地测试材料示意，引用不代表真实证据：

```json
{
  "target": {"scope": "domain", "domain": "cfd", "topic": "training-strategy"},
  "changes": [{
    "action": "supplement",
    "section": ["阶段训练与课程安排", "先拟合单步，再增加闭环时长"],
    "claim": "课程升级前独立检查短闭环误差",
    "scope": {"task": "流场预测", "data": "独立轨迹", "mode": "闭环课程训练"},
    "reason": "同一课程策略增加验收条件，不是新路线。",
    "old": "在此填该策略下实际存在的完整行或段落。",
    "new": "每次延长展开前，在独立轨迹上复查短时误差；若同步退化，先检查采样和多步损失的归约。",
    "evidence": [{
      "source": "sources/local-experiment.txt",
      "locator": {"line": 42, "end_line": 43},
      "quote": "在此填定位范围内与主张直接相关的原文。",
      "citation": "[相同工况的展开对照](https://example.org/experiment)",
      "scope": {"task": "流场预测", "data": "独立轨迹", "mode": "闭环课程训练"},
      "relation": "supports"
    }]
  }]
}
```

- `supplement` 使用选定 H2/H3 下唯一的完整行或段落作为 `old`。正文已有增量时无改动。`new_strategy` 用于通用、领域、模型或专项的 H3；同机制仍合并到原标题，确有不同机制才添加，并酌情补比较。保留的旧模型格式或领域专项缺具体 H2 时可用 `add_section`；通用综述用 `new_strategy` 同时创建所需 H2/H3，避免只有 H2 下的一条流程说明。不伪造 `old`。
- `correct` 填一条可唯一定位的旧句、替换句和 `old_scope`。`old_scope`、新主张 `scope` 和证据 `scope` 必须一致，证据关系为 `contradicts`；版本、任务、数据或训练模式不同应另列，不覆盖。`preserve` 和 `defer` 只填 `action`、`claim`、`scope`、`reason`。同一计划不要让修改互相覆盖或删除彼此的定位文本。
- 模型主张的 `scope` 必须包含精确 `version` 和 `mode`。`version` 可为语义发布版本、`git:<40位完整提交>` 、`arxiv:<论文ID>v<修订号>` 或 `doi:<正式发表论文DOI>`；发布配置、论文方法和本地复现模式分别标注，不为没有版本号的仓库杜撰发布版本。DOI 标识正式发表记录，实际读取的正文快照另记 SHA-256，不表示读取了该 DOI 的全部历史修订。精确版本保存在独立记录的 `documents[文档相对路径].versions` 数组；来源链接中的版本不自动算知识覆盖。已有文档需新增版本时，用带证据覆盖的 `review`，在该操作的 `versions` 数组显式给出完整覆盖列表，并同步更新相应知识；不向正文追加版本清单。若旧内容原先依赖整篇单版本声明，应在同一轮明确其归属；多版本文档纠错时，旧句和新句都应注明版本和模式。
- 新建主文时 `create` 提供 `title`、`intro`；单模型的 `intro` 只写核心知识概述，需用 `versions: ["arxiv:2211.02556v1"]` 提供精确适用版本，写入器将其放入 `training.provenance.json`；可选 `limitations` 作为审计中的来源证据边界，技术限制写相关策略；通用/领域主题的新元数据还需 `description` 和 `tags`，包含 `model-training`、`train:scope:<scope>`、`train:topic:<topic>`。通用/领域/模型专项在计划顶层 `references` 中按 `references/<name>.md` 提供新文件的 `title` 和 `intro`，在对应变更填 `reference`，同时从主文相应策略用相对路径链接。不能只有目录或占位内容。
- `review` 用于获准的既有通用或模型正文重组：`section: []`，`old` 是精确完整旧文，`new` 是完整综述（以换行结尾），`evidence` 是逐一核对的本地证据。`coverage` 为 `[{"section": ["知识点", "技术策略"], "evidence": [0, 1]}]`，索引从零开始；每个 H3（含比较段）均须映射到证据，全部证据须被使用。通用综述仍在策略段具名引用；单模型不列来源模块或来源链接，策略与证据的关系由 `coverage` 保留并写入独立记录。迁移前核对旧知识、负结果和限定条件的去向，在维护报告说明保留、合并或有依据的删除；重组不授权丢弃正确事实。旧文或证据变动会使令牌失效，原计划重跑不升版。新建模型专项可通过显式 `references` 声明和精确空骨架 `old` 使用 `review`；已有模型主文必须匹配完整旧文。新增主文继续用 `create` 与 `new_strategy`；不能用重组绕过逐策略证据审阅。
- `source` 相对计划路径或使用本地绝对路径，`locator` 使用搜索返回的起止行（单行可省 `end_line`）。工具核对该范围确有引用原文，并锁定证据文件快照；这不等于它能判断引用是否来自对应提交、是否真的支撑该主张、或多个标题是否同义。智能体或维护者必须在预览前核对这些语义，并区分实测结论与可迁移建议。

```bash
python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py merge \
  --assets skills/onescience-primitives/assets --plan /path/to/plan.json

python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py merge \
  --assets skills/onescience-primitives/assets --plan /path/to/plan.json --apply PREVIEW_TOKEN
```

先读 `diffs` 和 `outcomes`；确认后以预览给出的 `preview_token` 替换占位符。复制库找不到规划时显式传 `--template /path/to/model-training-knowledge-plan.md`。原文、证据、计划或模板变化后重新预览，不复用旧令牌。写入按文件替换，执行中遇到可捕获错误会恢复已替换的文件；若报告 `rollback_failed`，先查相应文件再运行，不能把跨文件写入视作断电可恢复的事务。`no_changes` 不写正文也不升版。

## 删除已有模型来源模块

仅进行格式清理时，不要求重新检索已核实知识。下面的专用迁移遍历现有模型的 `training.md`、`optimization.md`，并只沿它们的模型内链接读取训练专项。删除「参考来源」及旧「证据来源」H2 和其内容；之后还有其他技术 H2 时保留。被移除列表所定义的数字引用同时清理，代码围栏内的内容保留。规格、使用文件、模型元数据和通用/领域训练卡不改。

```bash
python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py remove-model-sources \
  --assets skills/onescience-primitives/assets

python skills/onescience-training-knowledge-fetch/scripts/offline_knowledge.py remove-model-sources \
  --assets skills/onescience-primitives/assets --apply PREVIEW_TOKEN
```

先审阅预览差异，再在用户已授权的范围内应用令牌。迁移与普通融合均把知识 Markdown 和 `training.provenance.json` 放进同一写入事务，来源记录按主文或专项的模型内相对路径区分版本、来源与正文 SHA-256。版本匹配只信任指纹一致的记录；旧声明仅供迁移和旧库只读兼容。记录变化会使写入令牌失效，重复迁移返回 `no_changes`。这不是新的模型元数据，也不是可独立召回的训练知识。

# 检索、结构化生成和多模态工具

仅用于任务明确需要的外部项目适配。既有 Primitives 和 Live Literature 仍负责科研知识检索。模型输出和召回即使结构合法，也不等于事实、授权或结论。所有项目资产保存数据、模型、处理器、索引和评估版本。

| 固定来源目录（各行 `SKILL.md`） | 本地适配与检查 |
| --- | --- |
| `14-agents/{langchain,llamaindex}` | LangChain 适配外部链路的输入/工具输出，LlamaIndex 适配文档 ingest、metadata 和查询。只复用获准的局部组件；记录分块、索引身份和引用定位，不引入第二套编排。 |
| `15-rag/{chroma,faiss,qdrant,sentence-transformers}` | Chroma 核对本地集合、持久化和元数据过滤；FAISS 锁定维度、距离和精确基线以测索引损失；Qdrant 另核过滤、schema 和访问授权；Sentence Transformers 锁模板、归一化与模型版本。用冻结查询集看召回、延迟和索引重建后的结果。 |
| `16-prompt-engineering/{dspy,guidance,instructor,outlines}` | DSPy 只对冻结开发指标优化并留出验证；Guidance/Outlines 的生成约束检查后端支持，失败要有上限；Instructor 的 Pydantic 约束用来验证结构，不保证字段值可信。禁止将重试绕过调用权限。 |
| `18-multimodal/{blip-2,clip,llava}` | BLIP-2 核对视觉编码器、桥接和语言解码器兼容；CLIP 固定双塔预处理和检索排序协议，不把相似度当医学判定；LLaVA 固定图像预处理与消息模板，对缺图/分辨率做回归。 |
| `18-multimodal/{segment-anything,whisper}` | SAM 输出记录点/框提示、尺度和 mask 坐标，按有标签的科学图像验 IoU 与漏检；Whisper 区分转录与翻译、固定分块和时间戳，检查领域术语及噪声失败。 |
| `07-safety-alignment/{constitutional-ai,llamaguard,prompt-guard,nemo-guardrails}` | 原则导向的自评来源应明确，独立测偏差；分类输出保留标签和误报/漏报；运行规则防御另测 schema 与可用性。只作辅助，不替代 OneSkills 的数据、训练与执行授权。 |

来源：Orchestra Research `773a52944ba4747a18bd4ae9ade53fff041adcbc`（MIT）。不注册托管检索、远端追踪或新增的职业判断能力。

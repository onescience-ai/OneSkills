# architecture_overview

OneScience DNABERT-2 本地封装分离架构代码、分词器、模型权重与分类检查点，提供目录校验、批量表示及分类器加载接口。

封装有三种不同交付物：分词器、序列级表示和分类器对象。判定是否兼容时先问下游要的是数组还是可调用对象。目录验证函数只返回路径，不会推断模型类别。

# parameter_scale

包装类本身不规定层数、词表或隐藏宽度。以本地 config.json 和已实例化 encoder.model 为准；区分基座参数、分类头和可选适配器，避免把目录大小当参数量。

若 N=1000、H=768，仅最终数组需 3,072,000 字节；这只是输出示例，并非固定隐藏宽度。读取配置时区分 hidden_size、num_labels 和 model_max_length，三者分别描述表示宽度、类别数及 token 上限。

# architecture_structure

从 architecture_dir 解析配置及 auto_map，动态加载类，从 model_dir 取权重。编码器切到 eval，按批分词，将 token 张量移至指定设备，取 last_hidden_state 或首个返回项，经 attention_mask 池化后汇合。

权重文件描述数值，架构目录描述如何构造对应对象。config.json 的 auto_map 是两者之间的接口约定，AutoModel 与 AutoModelForSequenceClassification 是不同的映射键；存在其中一个不保证另一个可解析。

# input_schema

模型目录至少有 tokenizer.json、vocab.txt、tokenizer.model 中一种及 *.safetensors 或 pytorch_model*.bin。架构目录需要 config.json、configuration_bert.py、bert_layers.py、bert_padding.py、flash_attn_triton.py。两目录可重合。

目录校验采用候选文件“至少一个存在”的规则，并不要求所有格式共存。仅有索引文件不能通过基础权重目录的 glob 检查；完整检查点分支却允许标准分片索引。两套检查面向不同对象。

# output_schema

目录验证器返回解析后的 Path，加载器返回对象。`embed` 返回按原输入顺序排列的二维 NumPy float32 数组，非分类概率或逐 token 输出。

若下游需要逐位置张量，池化后的数组已丢失位置轴，无法通过 reshape 恢复。分类器对象也不能按数组协议读取；接口验收要分别检查对象类型、轴含义与数值类型。

# shape_transformations

序列列表分批填充和截断为 `[b,L]`，隐状态 `[b,L,H]`，mean、max 或 cls 汇聚到 `[b,H]`，按轴 0 拼接成 `[N,H]`。长度限制作用于 token，不是字符。

最后一批允许不足 batch_size，结果按批顺序沿第一轴拼接。对 N=10、批量 8，两个池化块的首轴分别为 8、2，拼接后仍应为 10；不要按完整批数向下取整。

# key_dependencies

PyTorch、NumPy、Transformers；适配器恢复分支依赖 PEFT。local_files_only 限制下载，但 trust_remote_code 仍可能执行目录内代码。

目录存在检查本身只涉及文件系统，但导入模型包会加载 Python 依赖。若在 import 时出现 regex、torch 或 Transformers 异常，不应把它归为权重不完整。

# common_modification_points

架构和权重分开存放时显式传 architecture_dir。模型目录与已训练分类检查点的验证规则不同；修改分类数之前核对原分类头维度。

完整检查点优先识别单文件安全格式，其次为 PyTorch 单文件，再考虑分片。严格状态加载会检查参数键和形状；目录里同时存在多套产物时，应先核实真正被选中的那一套。

# implementation_risks

文件存在不保证格式、版本和映射正确。只使用已审计的本地代码与可信权重。报告截断、池化和分词器版本，避免混合不可比的表示。

动态导入允许执行本地 Python 文件。文件名正确、local_files_only=True 或模型目录位于本机都不是可信来源证明；审计时应分别记录代码和权重的摘要。

# code_references

- `src/onescience/models/dnabert2/__init__.py`
- `src/onescience/models/dnabert2/model.py`

- 入口导出见包内 __init__.py；model.py 中 validate_model_directory 与 validate_architecture_directory 负责布局检查，_validate_full_checkpoint 单独定义完整检查点文件集合。

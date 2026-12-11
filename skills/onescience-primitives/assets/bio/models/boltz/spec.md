# architecture_overview

OneScience 中的 Boltz1 和 Boltz2 分别由两个 LightningModule 实现。主干维护单 token 表示 s 与成对表示 z，前者沿 token 轴保存局部上下文，后者沿两条 token 轴保存相对位置、连接特征及交互信息。输入嵌入经两个线性投影广播到成对空间。recycling 每轮把上一轮表示经层归一化和线性层投回初始表示，再交给 Pairformer。

Boltz1 的主干由可选 MSA 残差和 Pairformer 组成，结构模块消费主干表征，distogram 和 confidence 头分别解释成对距离与候选结构的不确定性。Boltz2 增加可选模板分支、键类型嵌入和显式 DiffusionConditioning，并把多个任务头置于各自分支。版本差异涵盖数据契约、构造配置和结果字段。

# parameter_scale

- atom_s、atom_z 是原子级单体与成对表征宽度，token_s、token_z 是 token 级宽度，均由对应版本构造配置确定。
- num_bins 用于距离分箱头，pdistogram 按分箱理解为预测值。具体返回布局需结合版本头，尤其是 Boltz2 的 aggregate_distogram 选项。
- 主干的两条成对轴都随 token 数增长。成对张量持有 B × N_token × N_token × token_z 个元素，单 token 张量按 B × N_token × token_s 组织。候选结构另有样本轴或合并后的批次轴。

# architecture_structure

- InputEmbedder 产生 token 输入。s_init 投影单 token，z_init_1 与 z_init_2 分别沿两个 token 轴广播求和，再叠加相对位置及键特征。
- 由 token_pad_mask 的外积形成 pair_mask。Boltz1 可跳过 MSA，Boltz2 根据构造配置插入模板更新，并在该路径执行 MSA 更新。Pairformer 返回更新后的 s 和 z。
- DistogramModule 消费 z。结构模块消费主干与原子侧信息。Boltz2 在主干和结构模块间显式计算条件，版本专有的预测头按配置加入输出字典。
- 启用结构质量评估时，置信度头根据已有候选和主干表征生成 token 或 pair 级估计。置信度字段及其聚合结果随版本和开关变化。

# input_schema

- 模型前向入口消费版本对应的数据管线已经整理好的 feats 字典。模型规格中的 B、T 和 A 分别表示批次、token 数和原子数。
- token_pad_mask 与 token 表征共享 B、T 轴。atom_pad_mask 对应原子轴及坐标的有效位置，token mask 与 atom mask 分属两种粒度。
- token_bonds 进入成对线性层。Boltz2 的键类型分支另取 type_bonds 并转换为整型索引。所选嵌入与模板分支要求的其余字段按对应版本的数据管线提供。

# output_schema

| 接口 | 稳定字段或对象 | 解释边界 |
| --- | --- | --- |
| 两版 forward 的主干结果 | s、z、pdistogram | s 按 token 组织，z 按 token 对组织，pdistogram 带距离分箱语义 |
| 结构分支 | sample_atom_coords 等 | 坐标按原子轴组织，合并样本维时同时保留掩码与样本归属 |
| Lightning predict_step | exception、masks、coords、s、z | Boltz2 另暴露 token_masks。异常批次可只返回 exception |
| 质量分支 | pLDDT、PDE、PAE 及聚合量 | 名称和可用性取决于版本与头配置。聚合质量与局部质量不可混用 |

# shape_transformations

1. 输入 token 特征投影到 s，两个投影分别扩展单例轴，广播生成 z。
2. token mask 从 (B,T) 扩为两条 token 轴，成对掩码覆盖 (B,T,T)。
3. 主干保持 B、T 的组织。z 经距离头得到成对分箱量，结构和置信度分支另使用原子侧表示及候选对应关系。
4. 结果适配器把 sample_atom_coords 映射为 coords，并将 atom mask 作为 masks 返回。按原子有效位读取坐标，按 token 或成对轴读取相应质量字段。

# key_dependencies

- 两版入口在 onescience.models.boltz.boltz1 和 onescience.models.boltz.boltz2。
- 模型分别引用 boltzembedding 与 boltzembeddingv2、boltzmsa 与 boltzmsav2、对应 Pairformer 和结构/置信度模块。Boltz2 的模板层与 DiffusionConditioning 是该版本自己的组合。
- 组件落点见 bio.components.boltz-components。特征管线位于 onescience.datapipes.boltz。

# common_modification_points

- 扩展结果适配器时先确定其消费 forward 字典还是 predict_step 字典。坐标字段在两层接口中分别名为 sample_atom_coords 与 coords。
- 加入质量展示时按头配置声明可用字段，并把局部、成对与全复合物级别分开。保留被掩码位置的语义。
- 对比版本时固定待评估结构和评价指标。分别记录特征管线、权重版本、头配置和预测步异常批次数。

# implementation_risks

- 同名字段可能位于不同接口层，出现异常标志时跳过坐标及质量字段的读取。
- PAE、PDE 和 pLDDT 表示不同类型的模型内质量估计。应用中的结构准确性需用相称的独立证据复核。
- 缺少特定质量键时检查头配置以及预测步映射，避免把缺失值解释为零分。
- token 表征规模增长时，成对表示对内存更敏感。模型运行日志中的跳批和实际输出样本数应一起核对。

# code_references

OneScience 提交 44d7f1e7876f74b109b195415e9cad75154101fb。

- src/onescience/models/boltz/boltz1.py:150、269、1153
- src/onescience/models/boltz/boltz2.py:178、250、400、1056
- src/onescience/modules/diffusion/boltzdiffusionconditioning.py
- src/onescience/modules/encoder/boltztemplateencoder.py
- src/onescience/modules/head/boltzconfidencev2.py

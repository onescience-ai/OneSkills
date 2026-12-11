# 通用训练数据与表示

综述机器学习与深度学习中监督信号、特征变换、独立划分和数据消费方式的机制与取舍。数据表示在此指模型前的数据组织与统计变换；可学习编码结构归模型设计。独立单位和标签含义由任务定义，具体科研数据和科学约束由领域知识解释。

## 学习任务与监督信号

### 分类与连续目标回归

分类学习类别与输入之间的关系，回归学习连续目标的条件变化；目标类型决定预测值、损失和评价的语义。互斥多类、独立多标签和概率预测需要不同的输出解释，一条训练记录也不必等于一个独立评估单位。目标定义还包括预测时点和可用上下文，事后变量可导致训练时的虚假可预测性。

[既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177) [PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563)

### 配对、自监督与排序信号

配对数据以元素间关系而非单个标签建立学习目标，自监督从输入构造预测任务，排序信号描述候选的相对相关性。查询与文档的分组、正负例定义和等价样本决定训练信号，困难负例的价值也受假负例污染影响。训练批内去重只能约束当前批，不能据此推出跨训练和测试集合独立。

[既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 特征表示与数值变换

### 标准化与区间缩放

标准化按训练数据的均值和尺度重参数化特征，区间缩放按观测范围映射到给定区间。两者改变各维度对距离、正则和数值优化的相对作用，不能保证原始数据变为高斯分布。区间方法对极值敏感，也不能保证新样本仍落在训练范围内；训练折统计应用于验证和测试才保持估计边界。

[本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md) [本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md)

### 稳健缩放与样本归一化

基于中位数和四分位距的缩放降低极端值对尺度估计的影响，但保留的极端观测是否为错误仍需任务判断。样本范数归一化则在每条记录内部消除总体幅度，可能适合相似度建模，却会丢弃对幅值敏感的目标信号。它们改变的统计单位不同，不应因都叫归一化而互相替代。

[本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)

### 类别编码与特征扩展

独热编码适合无序类别，序数编码显式表达可解释的次序，可学习 Embedding 则将索引映射到训练得到的向量。多项式和交互扩展把部分非线性关系显式交给后续模型，代价是维度增长。特征列、类别表和缺失类别的处理构成持久化契约，目标标签编码与输入类别编码也有不同职责。

[本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md) [PyTorch 2.2.2：可学习嵌入](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/sparse.py#L15-L89)

## 缺失值与数据质量

### 统计插补与条件插补

均值、中位数、常量等简单插补以训练集统计替换缺失值，邻居或迭代插补则利用其他特征之间的关系。复杂插补增加表达和计算，也引入距离或条件模型假设；填充后的数值不等于已观测真值。所有需要估计参数的步骤都属于训练折拟合范围，不能借测试分布补全训练特征。

[本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md) [本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md)

### 掩码、异常值与样本契约

掩码区分有效元素和不可用元素，异常检查关注非法值、错误单位、标签越界和错位，而非机械删除一切稀有值。标签和输入的形状、顺序、唯一标识及有效分母定义损失实际看到的数据。稀有但真实的样本可能对目标关键，因此质量修复与改变训练分布需要分别说明。

[既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 预处理组合与泄漏控制

### 训练折拟合与 Pipeline

预处理中的统计量、特征选择、降维和模型参数共同从数据中学习。Pipeline 将这些步骤置于同一次训练调用与交叉验证折内，使验证数据经过训练折已拟合的变换。变换位于管道之外本身不必然造成泄漏，关键在于拟合使用了哪些样本；管道也不能纠正错误的分组或目标定义。

[本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)

### 分列处理与多路特征组合

混合数据可按数值、类别或文本分支采用不同变换，再拼接为共同输入。ColumnTransformer 以列划分职责，FeatureUnion 以多个变换分支组合表示；输出列顺序和各支维度影响后续模型。监督式特征变换还依赖标签，必须与其他学习步骤共享正确的训练边界。

[本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md)

## 数据划分与独立性

### 时序窗口与配对比较

以原始时间轴为单位先划分，再在各自范围内构建输入与目标。间隔或剔除重叠的长度取决于历史跨度、预报范围和任务要求。按时间块比较候选与参照时，对齐起报时间、目标和空间权重，报告每块的有效覆盖。重叠滑窗共享观测，格点也可能随天气过程或工况相关。独立单位不足时报告描述结果和局限。

滚动开发或内部多折评估时，归一化、分位阈值等需要拟合的变换只用该折训练段，候选与参照沿同一口径。最终运行按已采纳训练范围重新拟合并冻结变换。历史访问记录以原始样本和关联组身份覆盖输入、标签和相关分组。测试反馈参与后续选择后，新方案的独立确认依赖未接触且获准的数据。

### 随机与分层划分

随机划分适用于抽样单位近似独立且目标是同分布新样本的情形；分层进一步维持标签比例，减少部分划分波动。分层不处理主体重复、相邻窗口或时间依赖，因而不能替代独立性假设。固定随机状态帮助复查同一划分，但划分是否合理取决于要支持的泛化结论。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)

### 分组与时间划分

分组把来自同一主体或来源的相关记录放在同侧，时间划分遵循过去训练、未来检验的目标。滑动窗口、标签覆盖区间和派生记录可能跨越边界，需要与组键一起解释。跨组或跨时段性能支持的是已测试条件下的外推，而不是任意领域迁移。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)

## 数据增强与样本覆盖

### 标签保持变换

增强通过生成语义等价的训练视图改变模型所见变异，成立条件是目标在变换后仍正确。图像几何变换可能同时改变坐标或掩码，序列和结构任务的可用变换也受对象语义约束。随机增强通常只在训练施加，测试时增强属于另一个需固定的预测协议。

[既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)

### 重采样、类权重与困难样本

重采样改变样本出现频率，类权重改变每个样本对目标的贡献，困难样本挖掘则引入当前模型相关的选择过程。三者都可能改变训练分布与目标，却不总有相同的梯度方差或概率解释。选择训练子集之外的信息作为负例或困难样本可能污染评估边界，增量收益也需兼顾非目标切片。

[既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

## 流式与并行数据消费

### worker 分片与去重

流式数据常由迭代器逐条产生，多 worker 若各自遍历完整数据副本就可能重复消费。PyTorch 2.2.2 的 IterableDataset 为各 worker 创建独立对象副本，允许按 worker 信息或初始化函数分配不同区间。分片机制应与记录标识和重数对应，不能只依据读取速度推断数据覆盖正确。

[PyTorch 2.2.2：可迭代数据与 worker 分片](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataset.py#L75-L91)

### 尾批与有效消费量

迭代数据的加载器长度通常只能从数据集长度和批大小估计，多 worker 各自产生尾批时会偏离简单整除关系。丢弃尾批可能同时丢掉多个 worker 的不足批，因此名义轮次不唯一决定实际样本数。实际消费量与有效元素数提供训练预算和目标归约的依据，与数据集元信息长度应区分。

[PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)
- [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177)
- [PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)
- [本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md)
- [PyTorch 2.2.2：可学习嵌入](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/sparse.py#L15-L89)
- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)
- [PyTorch 2.2.2：可迭代数据与 worker 分片](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataset.py#L75-L91)
- [PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201)

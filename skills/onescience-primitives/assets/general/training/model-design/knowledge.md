# 通用模型选型与组件设计

系统总结传统机器学习与深度学习的架构、表示、交互机制和组件取舍，为不同领域的模型设计提供可复用的基础知识。架构能力、数学形式和高效实现分别讨论，领域科学约束由领域知识承载。下文的框架实现据本地 PyTorch 2.2.2 源码核对；传统学习和跨领域方法还参考仓库已存综述，不据这些资料作跨任务性能排名。

## 传统机器学习模型

### 线性模型

线性回归以特征的加权和描述连续目标，逻辑回归将线性评分映射为类别概率。线性结构便于分析系数与特征关系，但未显式构造的非线性交互无法直接表示。Ridge 用平方系数惩罚控制幅度，Lasso 通过绝对值惩罚形成稀疏系数，ElasticNet 结合二者；特征尺度会改变正则项对不同维度的相对作用。多项式或交互特征可增强表示能力，同时增加维度和过拟合风险。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md) [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)

### 树模型

决策树通过递归条件划分，把特征空间分成具有局部预测规则的区域，能表达非线性和特征交互。树深、叶样本数和剪枝控制划分粒度；更细的分区提高拟合能力，也使模型对有限样本和扰动更敏感。树的阈值划分与基于距离的模型不同，不依赖统一的欧氏尺度，但类别和缺失值的支持方式仍由具体估计器决定。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)

### 集成学习

Bagging 通过多份重采样数据训练多个基学习器并聚合结果；随机森林还在划分时引入特征随机性，以降低树之间的相关性。Boosting 则逐步增加基学习器纠正当前目标下的误差，阶段数、基学习器容量和步幅共同影响拟合。投票直接组合预测，Stacking 学习组合器，两者并非同一种训练机制。集成的存储和预测成本通常随成员增加，不能由单棵树的解释性推出整个集成易于解释。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)

### 核方法

核方法通过相似度函数表达非线性关系，SVM 在该表示下寻找受正则化控制的分隔边界，SVR 则对误差设置容忍区间。线性核、RBF 核和多项式核带来不同的相似度假设；惩罚系数与核尺度共同决定平滑程度。基于距离的核对特征缩放敏感，核矩阵或支持向量规模也可能成为大样本训练与预测的成本来源。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md) [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)

### 概率模型

朴素贝叶斯将类别条件下的特征独立性作为可计算的建模假设，以先验和各特征的条件分布组合后验评分。Gaussian、Multinomial 和 Bernoulli 变体分别对应连续值、计数和二元特征的分布假设。假设带来较简洁的估计过程，也限制对强特征依赖的表达；给出概率数值并不自动意味着概率已校准。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

### 策略比较

线性模型的主要偏置是线性可分或可回归结构，树及其集成通过分区表达非线性交互，核方法通过相似度表达平滑关系，概率模型显式引入分布假设。候选的价值取决于特征结构、独立样本量、解释需求以及训练和预测预算；资料中的默认值和经验样本量分界不构成通用选择阈值。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)

## 深度学习骨干网络

### 多层感知机（MLP）

MLP 由仿射映射与非线性激活复合形成，能够学习固定向量维度之间的非线性交互。隐藏宽度决定中间表示维度，深度增加组合层次；若只堆叠线性映射而没有非线性，其表达仍等价于一个仿射映射。MLP 本身没有空间邻接或图连接的共享假设，直接展平结构化输入会改变参数开销和可利用的结构信息。

[PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82) [PyTorch 2.2.2：ReLU 激活](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L96-L130)

### 卷积神经网络（CNN）

CNN 将局部核应用于规则排列的位置，并在不同位置共享参数，以局部模式和逐层扩展的感受野组织信息。卷积维数对应输入轴结构，步幅影响采样密度，填充决定边界附近的计算。适用于局部模式可复用的规则张量；长距离关系需要更深堆叠、扩张核、多尺度或其他交互组件，不能把卷积天然局部当成全局依赖已解决。

[PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262)

### 循环神经网络（RNN）

循环网络把历史信息压缩到逐步更新的隐藏状态。LSTM 以输入、遗忘和输出门控制记忆通路，GRU 以更新和重置门调节状态更新；门控改变信息保留机制，并不消除顺序递推的依赖。双向结构能同时利用两个方向的上下文，因此与只能访问过去的在线预测具有不同的输入条件。

[PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664) [PyTorch 2.2.2：GRU 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L896-L945)

### Transformer

Transformer 组合注意力、逐位置前馈网络、残差和归一化，通过内容相关的权重实现位置间的信息交换。编码器、自回归解码器和编码器-解码器的差异主要涉及交互方向与信息来源。注意力掩码控制允许的连接，位置表示提供顺序或相对关系；标准稠密注意力的序列交互成本随长度二次增长，适合性取决于上下文价值与实际资源预算。

[PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026) [PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

### 图神经网络（GNN）

消息传递式 GNN 沿给定的边构造消息，再通过加和、均值或最大值等聚合更新节点表示。图结构提供可变邻接和参数共享方式，适用于关系结构而非只适用于规则网格。消息函数可依赖源节点、目标节点和边属性；聚合与图读出共同影响对节点顺序和图大小的响应，边的定义本身也是模型假设。

[本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md)

### 神经算子

神经算子以函数到函数的映射为目标，区别于只在固定特征向量上预测标量的接口。现有资料中的谱算子通过频域模式混合产生全局交互，分支-主干结构则用输入函数编码与查询坐标表示组合输出。离散化方式、查询布局、谱截断和训练分辨率仍影响适用性；算子表述不保证任意网格、边界或分辨率上的无条件泛化。

[本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)

## 数据表示与编码

### 特征编码与可学习 Embedding

独热编码把离散类别映射到互不重叠的指示维度，可学习 Embedding 则把类别索引映射到共享的低维向量表。后者的向量关系由训练目标形成，能够压缩高基数输入，但未见类别、padding 和索引语义仍需要明确的表示。数值缩放与类别查表属于不同操作；给无序类别直接赋整数会向某些模型引入不应存在的距离或顺序。

[PyTorch 2.2.2：可学习嵌入](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/sparse.py#L15-L89) [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)

### Patch 编码

Patch 编码将规则空间或时空块映射为 token，以减少后续交互的位置数量并保留块内信息。块大小影响 token 数、局部信息压缩和可表达的细节；重叠或多尺度块改变信息交换和重建条件。它是输入结构适配，不等价于只改变训练微批；领域中的网格几何和边界处理不由通用 patch 机制自动解决。

[本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

### 图结构与位置编码

图模型以节点、边和属性表达关系，序列与空间注意力模型则需要输入位置或相对关系来区分内容相似但位置不同的元素。位置可作为显式坐标或额外编码进入表示；具体坐标系、对称性和外推条件取决于编码设计。通用编码提供关系载体，周期晶胞、地球坐标和特定科学边界应在领域层展开。

[本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md) [本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

## 局部特征建模

### 普通卷积与空洞卷积

普通卷积在连续邻域中混合通道和局部位置，空洞卷积在核采样点之间引入间隔，在不同比例增加参数的条件下扩大覆盖范围。空洞率和层间组合改变实际采样结构，覆盖范围大不等于每个局部细节都被同样捕获。填充、步幅和核间距共同决定边界响应与输出尺寸。

[PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262)

### 深度可分离卷积

逐通道卷积独立处理各输入通道，后接逐点卷积完成通道混合，从而将空间和通道建模分解。相较完整卷积，这种分解限制了单层交互形式，同时减少某些维度上的参数与运算。PyTorch 分组参数可表达逐通道阶段，但一个逐通道卷积不等于完整的深度可分离模块；实际速度还受算子实现与数据布局影响。

[PyTorch 2.2.2：分组与逐通道卷积](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L22-L40) [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)

### 局部注意力与局部消息传递

局部注意力把相关性加权限制在窗口或邻域，局部图消息则沿给定边聚合邻居信息；二者都以连接范围限制信息传播。窗口、图边及堆叠层数决定远处信息可经过的路径，跨窗口连接或层次结构可进一步扩展覆盖。稀疏的数学连接只有配合利用其结构的实现才可能减少实际计算。

[PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md) [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md)

## 全局与长程依赖建模

### 全局注意力

全局注意力通过 Query 与 Key 的相关性计算对 Value 的加权和，使任意允许位置之间直接交互。多头设计在多个投影子空间组织关系；序列长度、总隐藏维度与头维度共同影响开销和表达。稠密自注意力通常具有二次位置交互成本，交叉注意力则与两侧长度的乘积相关。详细知识：[注意力机制及其设计变体](references/attention-mechanisms.md)。

[PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

### 稀疏与受限范围注意力

窗口、因果或图连接模式通过约束可交互的位置，引入不同的信息路径。局部范围降低远处直接交互能力，多层传播或全局节点可补充连接。显式添加一个稠密掩码仍可能计算完整矩阵，因此受限连接、块稀疏计算和实际显存节省是不同层次的结论；现有资料不足以给各种稀疏模式统一排名。

[PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md) [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md)

### 频域建模

频域方法把空间或时间信号变换为模式系数，在这些模式上混合、滤波或学习映射，再回到目标表示。它可用全局支持的基函数组织交互，谱截断控制保留的模式数量，同时可能损失局部高频结构。有限域、非周期信号和不规则采样的处理决定了这种表示如何适配输入，不能仅凭 Fourier 变换就假定所有边界都成立。

[本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)

### 策略比较

注意力按内容显式建立位置联系，受限注意力改变允许的信息路径，频域方法在全局基函数上组织信息。三者分别受序列长度、连接结构和频谱表示条件影响；理论运算阶数、真实吞吐和训练表现应作为不同证据讨论。线性注意力和 SSM 的原始方法资料尚未在本轮本地来源中核验，因此未补造其详细变体结论。

[PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md) [本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)

## 时序建模

### 循环与门控状态建模

循环状态在每一时点汇入当前输入和过去的压缩表示，门控调节信息写入与保留。LSTM 显式区分记忆单元和输出状态，GRU 采用另一组门控更新，因而它们的状态接口及参数构成不同。状态压缩适合逐步接收输入，但不等同于保留全部历史位置供任意查询。

[PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664) [PyTorch 2.2.2：GRU 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L896-L945)

### 时序卷积与时序注意力

一维卷积沿时间轴共享局部模式，空洞采样和多层堆叠扩展历史覆盖；注意力通过内容相关权重聚合允许的历史位置。在线任务要求二者都排除未来输入，卷积填充和注意力掩码决定是否满足该条件。固定窗口压缩、并行计算和随历史增长的成本是两类方法的重要差异。

[PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

### 自回归与直接多步

自回归预测把已生成输出作为后续输入，便于复用单步模型，但误差会随反馈改变输入分布。直接多步以给定历史同时或分别输出多个时效，避免相同形式的逐步回灌，代价是输出接口和训练覆盖与预测时距绑定。二者是输出组织方式，可与卷积、循环或注意力骨干组合；训练展开和课程安排另归训练策略。

[本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)

## 多尺度建模

### 编码器-解码器与层次化表示

编码器逐级压缩位置、扩大信息覆盖，解码器把粗层表示映射回目标分辨率。高分辨率旁路或多层融合可补充压缩时丢失的细节，但不能凭空恢复监督中不存在的信息。层次结构同时改变 token 或节点数量、参数共享位置和信息传递路径，其价值与目标尺度有关。

[本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)

### 空洞采样与多分辨率组合

空洞卷积通过改变核采样间距扩展单层覆盖，多分辨率分支则在不同采样密度上保留表示并进行交换。前者不必先降低输入分辨率，后者可控制大尺度计算量，但需要处理对齐和重建。二者可以组合，不能把感受野扩大直接等同于跨尺度信息已被充分保留。

[PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262) [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md)

## 特征交互与融合

### 拼接与加权融合

拼接保留各分支的独立维度，再由后续映射学习交互；加权和在对齐的表示空间组合信息，要求形状及含义可匹配。权重可以固定或学习，两者对模型容量和分支尺度敏感性的影响不同。特征联合增加维度与数据流，不自动证明新分支带来独立信息。

[本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md) [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)

### 门控与交叉注意力

门控以输入相关的系数调节信息通过量，循环单元展示了保留旧状态和写入新信息的一种门控形式；交叉注意力让一侧 Query 查询另一侧 Key/Value，以关系权重对齐和聚合。门控主要控制通路，交叉注意力还显式建立跨元素关联，不能仅因二者都有权重就视为同一机制。

[PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664) [PyTorch 2.2.2：GRU 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L896-L945) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

## 几何与对称性建模

### 不变表示与等变表示

不变表示在指定变换下保持输出不变，等变表示则让输出按约定的变换规则变化。距离等不变量有助于移除不需要的坐标依赖，而方向敏感输出可能需要保留相应的变换信息。二者服务不同输出语义；具体群作用、几何编码和实现约束才决定模型是否具备性质，不由模型名称或数据增强自动保证。

[本地参考：已存不变/等变及生成结构综述](../../../matchem/training/model-design/knowledge.md)

### 集合聚合与几何消息传递

加和、均值和最大值等对称聚合可构成不依赖邻居排列的汇总；消息函数仍决定几何信息怎样进入节点更新。边上的距离、方向或其他关系编码会改变可表达的信息，聚合本身不保证旋转等变。通用原则是区分排列对称与空间变换对称，周期性结构及具体科学约束留给领域层。

[本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md) [本地参考：已存不变/等变及生成结构综述](../../../matchem/training/model-design/knowledge.md)

## 生成式模型设计

### 自回归生成

自回归生成把联合输出分解为有序条件预测，已生成部分为下一部分提供条件。因果掩码使训练时的并行计算遵循相同的可见性约束，生成时仍存在顺序依赖。输出顺序和粒度会影响模型学到的条件关系，该机制既能用于离散序列，也能作为结构化输出设计的一部分。

[PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

### 扩散与流匹配

现有领域综述分别以逐步去噪和学习输运速度场描述两类生成路线。它们都可以以外部输入作为条件，但目标参数化、采样轨迹与数值求解方式不同；采样步数也是质量和成本的一部分。此处仅提炼两种机制的通用区别，不把特定领域的生成有效性和单次研究结果推广为一般优势；VAE/GAN 的完整证据仍待补充。

[本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [本地参考：已存不变/等变及生成结构综述](../../../matchem/training/model-design/knowledge.md)

## 概率与不确定性建模

### 概率分布预测头

概率头输出分布参数而非只有单个点值，例如高斯头输出均值和正方差，并以负对数似然度量观测在预测分布下的合理性。方差参数的合法化和数值稳定处理属于结构与目标的一部分。分布假设限制可表达的偏态、多峰和尾部形状，似然改善也不保证所有切片均校准。

[PyTorch 2.2.2：高斯负对数似然](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L301-L401)

### 分位数与集合表示

分位数输出描述特定概率水平的位置，集合则通过多份预测表达分布变化。边际分位数并不唯一确定变量间或时间间的联合依赖，多个模型的离散预测也不能自动视为可靠的不确定性估计。现有资料支持区分边际产品和联合生成，深度集成和贝叶斯网络的专门训练推断结论尚未由本轮原始资料补齐。

[本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

## 网络连接方式

### 残差与跳跃连接

残差连接把变换输出与参考表示相加，使组件学习相对于参考的修正；维度不同时需要投影或其他对齐。跨层跳跃连接还可以通过拼接传送不同层次的特征，因此它与残差加法并非同义。连接改变信息和梯度的路径，但不能脱离归一化位置、组件容量和训练协议来推断稳定收益。

[PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767) [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

### 门控连接

门控连接用输入或状态相关的系数控制不同通路贡献，LSTM/GRU 的状态更新给出具体可计算形式。与固定残差加法相比，门控增加条件选择能力，也引入额外参数及可能的饱和行为。门控形式应与被保留信息的语义对应，不能把通路权重直接解读为因果解释。

[PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664) [PyTorch 2.2.2：GRU 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L896-L945)

## 归一化与激活设计

### 批归一化（BatchNorm）

BatchNorm 在规定的批与空间维度估计每通道统计量，再施加可学习仿射变换。启用运行统计时，训练使用当前批的统计，评估使用累计统计，因此微批结构和训练/评估模式会影响数值。梯度累积增加每次参数更新所见样本数，却不会自动把多个前向合并成同一次批统计。

[PyTorch 2.2.2：批归一化与运行统计](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/batchnorm.py#L237-L289) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 层归一化与组归一化

LayerNorm 在每个输入的指定末尾维度计算统计量，GroupNorm 将通道分组后在组内归一化；二者的统计不依赖把不同样本放在同一批。归一化轴、仿射参数形状和通道分组决定它们与输入布局的兼容性。它们与 BatchNorm 的差别是统计组织方式，不能仅依据批量大小给出通用性能排名。

[PyTorch 2.2.2：层归一化](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/normalization.py#L89-L135) [PyTorch 2.2.2：组归一化](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/normalization.py#L209-L252)

### 激活函数

ReLU 用分段线性门限引入非线性，GELU 则以平滑的输入相关权重调节值。激活与仿射层组合后扩大可表达的函数集合，导数形态也影响梯度传播。非线性选择和归一化、初始化及精度相互作用，源码公式证明运算语义，不证明某个激活对所有任务优越。

[PyTorch 2.2.2：ReLU 激活](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L96-L130) [PyTorch 2.2.2：GELU 激活](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L647-L687) [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)

## 输出层与预测头设计

### 分类头与回归头

分类头输出类别评分，二元、多类互斥和多标签目标对应不同的概率与损失语义；回归头输出连续量，输出尺度及约束与目标单位相关。线性层只是可用的参数化映射，其输出维度本身不能定义任务语义。交叉熵接受的标签形式、掩码和归约，与回归误差目标需要分别解释。

[PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177) [PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563) [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)

### 多任务与结构化输出

多任务头共享部分表示并为不同目标保留独立解码，结构化输出还须表达位置、元素或变量之间的对应关系。共享有助于复用信息，也可能产生目标冲突；不同头的量纲、有效元素数和权重会改变共同更新。检索评分、检测坐标、分割掩码和概率输出不是可直接互换的预测头。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md)

## 混合架构设计

### 局部组件与全局组件组合

卷积或局部消息传递可以表达邻域结构，注意力或谱混合可以提供不同形式的全局交互。串联组合先改变表示再交互，并联组合保留分支后融合；二者的接口、成本和潜在信息瓶颈不同。组合是否有意义取决于互补能力，单纯增加参数并不证明组件机制有效。

[PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md) [本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)

### 共享表示与多分支解码

共享骨干让不同输入或目标复用表征，分支则保留不同分辨率、变量或任务所需的表示。共享减少重复组件，但把不相容的统计或目标压到同一表示可能限制性能。组合后的贡献需要与容量相近或训练预算可比的方案区分；MoE 和 SSM+Attention 的专门路由与训练证据本轮尚未核验。

[本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

## 预训练模型结构适配

### 预测头替换与冻结表征

预测头替换保留预训练骨干的表示能力，只学习与新目标匹配的输出映射；冻结骨干进一步减少需要更新的参数及优化器状态。它要求输入编码和表征仍包含目标所需信息，不能仅靠换输出维度解决根本的输入或任务差异。全量微调允许骨干适应新数据，同时带来更大的更新范围和资源需求。

[既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 低秩适配（LoRA）

LoRA 将权重增量表示为两个低秩矩阵的乘积，冻结原权重并训练增量参数。秩与目标模块限制可更新方向，减少可训练参数不意味着激活内存和全部训练开销同比例下降。适配器权重依赖具体底模和模块接口，不能单独当作完整模型或状态续训快照；本轮沿用既有 PEFT 知识，没有重新核验全部上游实现。

[既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 模型轻量化与效率设计

### 结构分解与参数共享

逐通道/逐点分解将完整卷积的空间和通道交互拆开，线性低秩增量则限制可学习更新子空间；共享参数在多个位置或步骤复用映射。这些做法减少的是不同类型的自由度或计算，不保证得到相同的表示能力。完整训练内存还包括激活、梯度和优化器状态，不能只按参数量评价效率。

[PyTorch 2.2.2：分组与逐通道卷积](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L22-L40) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 高效注意力实现

FlashAttention 类融合实现通过计算组织和中间结果管理降低内存访问开销，目标是计算相同数学形式的注意力，而非把全局交互改成稀疏或低秩交互。实际可用内核受设备、数据类型、形状和框架版本限制；PyTorch 2.2.2 的接口说明支持多种实现，未据此在本机 CPU 或其他加速器上宣称实测收益。

[PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

## 模型规模与容量设计

### 深度、宽度与隐藏维度

深度增加变换的复合层次，宽度和隐藏维度扩大中间表示及参数矩阵；它们同时改变激活、参数和优化成本。注意力头数还受总嵌入维度及每头维度约束，不能把增加头数等同于不受限制地增加独立能力。容量收益受可用信号、训练优化和正则化影响，参数规模不是泛化能力的直接度量。

[PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82) [PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

### 感受野与上下文容量

卷积的核、步幅、层数和空洞率影响覆盖的输入范围，注意力通过允许连接的位置决定可访问上下文，循环模型则以状态压缩保留历史。可访问范围不等于实际利用的信息量，扩大输入还可能增加噪声或改变资源瓶颈。模型容量和数据规模之间的关系宜由学习曲线及可比对照描述，不能从一个数据集推导通用规模规律。

[PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

## 模型架构搜索

### 人工候选与受限结构搜索

人工架构设计以数据结构和目标能力形成有限候选，受限搜索可把深度、宽度、核大小或组件选择表示为参数空间。网格和随机搜索能在给定空间内评价候选，但不等同于已实现可微 NAS 或进化式架构搜索。搜索质量还受训练预算、数据独立性和选择偏差影响；本轮资料只支持这一通用搜索层面的总结。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

## 模型架构选择策略

### 数据结构与归纳偏置驱动

固定向量、规则张量、序列和关系结构分别给出不同的邻接、顺序和共享假设。线性或树模型提供可比较的结构较简单基线，卷积强调局部重复，注意力强调内容相关交互，图模型强调给定关系。选择过程的核心是这些偏置是否匹配目标信号，而非把某个数据类型永久绑定到一个骨干。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md) [PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md)

### 数据规模、资源与预训练驱动

预训练权重提供可复用表征，但输入编码、目标接口、许可和训练支持限制其可用范围。冻结、低秩和全量微调是不同的容量调整方式；数据规模不足、资源受限或目标差异很大时，它们的取舍也不同。有效上下文、训练峰值内存、预测延迟与独立评测共同限定可行候选，公开排名和下载量不能代替目标任务证据。

[既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)
- [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)
- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)
- [PyTorch 2.2.2：ReLU 激活](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L96-L130)
- [PyTorch 2.2.2：局部卷积与空洞采样](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L177-L262)
- [PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664)
- [PyTorch 2.2.2：GRU 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L896-L945)
- [PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026)
- [PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767)
- [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)
- [本地参考：图消息构造与聚合](../../tools/torch_geometric/references/message_passing.md)
- [本地参考：已存神经算子与几何建模综述](../../../cfd/training/model-design/knowledge.md)
- [PyTorch 2.2.2：可学习嵌入](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/sparse.py#L15-L89)
- [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md)
- [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)
- [PyTorch 2.2.2：分组与逐通道卷积](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/conv.py#L22-L40)
- [本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md)
- [本地参考：已存不变/等变及生成结构综述](../../../matchem/training/model-design/knowledge.md)
- [PyTorch 2.2.2：高斯负对数似然](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L301-L401)
- [PyTorch 2.2.2：批归一化与运行统计](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/batchnorm.py#L237-L289)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [PyTorch 2.2.2：层归一化](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/normalization.py#L89-L135)
- [PyTorch 2.2.2：组归一化](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/normalization.py#L209-L252)
- [PyTorch 2.2.2：GELU 激活](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L647-L687)
- [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177)
- [PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563)
- [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

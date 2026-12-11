# 通用模型训练方法与策略

综述参数学习、目标设计、正则化、迁移、数值精度与训练状态的主要机制。传统机器学习依照估计器的拟合接口和模型假设学习，梯度更新、累积和激活重算只适用于相应的可微训练过程。不同路线的配置和资源影响以适用条件描述，不提供跨任务默认配方。

## 优化方法

### 随机梯度与动量

随机梯度方法以小批估计目标梯度，按学习率更新参数；动量进一步保存历史梯度的累积方向，改变更新的平滑程度与记忆长度。Nesterov 等变体以不同方式结合当前位置和历史方向，各框架实现的具体约定可能不同。优化器状态属于训练轨迹的一部分，动量与学习率不能脱离批量、目标尺度和预算独立解释。

[PyTorch 2.2.2：SGD 与动量公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/sgd.py#L99-L180)

### 自适应梯度与 AdamW

AdamW 用一阶和二阶梯度统计调节不同参数的更新尺度，并以独立于自适应梯度项的方式施加权重衰减。它与把平方参数惩罚简单加入所有优化器的损失并不普遍等价，参数组是否衰减也会改变学习目标。额外状态增加内存，切换优化器时原有学习率和衰减值不构成可直接复用的最优参数。

[PyTorch 2.2.2：AdamW 更新公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/adamw.py#L212-L277) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 策略比较

SGD/动量与自适应方法在更新状态、参数尺度调节和额外存储上不同。较合适的优化器取决于目标几何、数据、正则与可投入的搜索预算，默认配置之间的单次比较不足以支持算法排名。传统估计器可能使用解析解、树构建或其他优化过程，不能统一套用深度网络的梯度配方。

[PyTorch 2.2.2：SGD 与动量公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/sgd.py#L99-L180) [PyTorch 2.2.2：AdamW 更新公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/adamw.py#L212-L277) [本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)

## 学习率与训练阶段

### 预定衰减与分段调度

预定调度把学习率与已定义的训练进度绑定，例如按阶段或固定间隔衰减；预热可视为开始阶段的幅度安排。进度单位可以是更新、轮次或样本量，变更批量或累积时它们不再自动等价。阶段间是否保留优化器状态、改变可训练模块或重设学习率，决定了阶段衔接的语义。

[PyTorch 2.2.2：阶梯学习率衰减](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/lr_scheduler.py#L362-L408) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 验证驱动调度与早停

验证驱动调度在观测指标停滞时降低学习率，早停则从多个训练时点中选择停止或保留的模型。指标方向、评估频率、耐心窗口和阈值共同定义反馈过程。验证越频繁并不意味着有更多独立证据，最终测试也不应成为不断反馈更新的调度信号。

[PyTorch 2.2.2：验证驱动学习率](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/lr_scheduler.py#L953-L1017) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

## 损失函数与目标组织

### 分类目标

交叉熵将类别预测与标签分布联系起来，类别索引和软标签具有不同的输入形式；多标签目标则允许多个类别同时成立。类别权重、忽略标记和有效元素分母改变实际目标，不能只比较一个总损失数值。预测头输出的评分、概率变换和损失计算还应在数值上保持兼容。

[PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177)

### 回归与概率目标

平方误差对较大残差施加更强惩罚，绝对误差的增长方式不同，因此改变目标会改变模型偏好的误差结构。概率负对数似然同时评价位置和分布尺度，额外引入分布形式和合法参数约束。归一化空间训练与原单位评估各有含义，损失变小不自动意味着所有实际误差指标同步改善。

[PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563) [PyTorch 2.2.2：高斯负对数似然](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L301-L401) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

### 多目标加权与有效元素归约

多个目标以权重组合时，量纲、尺度、掩码和样本数量共同决定各项对梯度的影响。按微批均值再平均，只有在微批有效元素数相同等条件下才与全窗口等元素权重一致；变长序列应以实际目标定义分母。多卡归约还可能引入进程间平均系数，多目标总损失下降不足以证明每项目标受益。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177) [PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563)

### 对比、检索与蒸馏目标

配对、排序和列表监督为检索提供不同的比较单位，负例池的范围直接参与目标定义。梯度累积不会自动把多个前向的候选合并为同一次对比损失可见的负例池。蒸馏以教师的输出或表示形成额外目标，教师身份、温度和输入语义影响可迁移信息，候选价值需与未蒸馏的同接口学生区分。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 正则化与泛化控制

### 权重惩罚与解耦衰减

L1、L2 惩罚分别偏向不同的参数结构，影响取决于特征尺度及模型参数化。解耦衰减把收缩写入更新规则，在自适应优化中不能普遍用相同数值的 L2 损失替代。参数组选择决定哪些权重受约束，验证集上的选择仍需与最终泛化评估分开。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md) [PyTorch 2.2.2：AdamW 更新公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/adamw.py#L212-L277)

### Dropout

Dropout 在训练时随机屏蔽部分元素并按保留概率缩放，评估时通常使用确定性映射。它改变每次更新的激活与梯度路径，属于模型内的随机正则机制，与数据增强及早停的作用位置不同。概率、插入位置和序列状态共享方式影响行为，不能只从名称推出固定的泛化收益。

[PyTorch 2.2.2：Dropout 随机正则化](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/dropout.py#L35-L67)

### 早停与数据增强

早停以验证轨迹控制有效拟合程度，数据增强则扩展训练输入的可见变化。二者分别作用于训练时长和数据分布，可以与权重正则组合，但需要相容的标签与评价协议。增强不一定增加独立样本数，早停也不是对优化不足和数据漂移的通用修复。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

## 初始化、预训练与迁移

### 从头学习与冻结表征

从头训练根据初始化和数据学习全部指定参数，冻结表征则保持已有骨干只学习目标映射。冻结减少更新范围和相应优化器状态，但依赖表示对新任务的适配性；全量微调允许改变表示，所需数据和预算也不同。输入编码、特征顺序和预测头语义决定权重能否被合理复用。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

### 部分解冻与参数高效微调

部分解冻按模块选择更新范围，LoRA/adapter 以附加或受限参数化适应目标，两者都介于冻结与全量更新之间。阶段性解冻改变优化变量集合，低秩适配改变可用的增量子空间。保存的适配器需要底模和模块身份才能重载，独立适配器文件不提供完整续训状态。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

## 批量、梯度累积与并行更新

### 微批与梯度累积

梯度累积在多次前向/反向之间保留梯度，以较小的激活驻留量形成一次较大的名义更新。等长微批下，每设备微批、累积次数和同步数据并行进程数的乘积描述名义样本量；变长元素、尾批和异常跳步需要另外计量。分批前向仍会改变 BatchNorm 统计或批内对比关系，因此不无条件等价于一次大批前向。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [PyTorch 2.2.2：批归一化与运行统计](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/batchnorm.py#L237-L289)

### 数据并行与模型分片

数据并行进程处理不同样本并同步梯度，张量或流水线并行则拆分模型计算；后两者的 rank 不能重复计算为新增的数据副本。梯度归约、分片优化器和调度单位影响更新语义，内存还包含通信及重组开销。理论拓扑和实际峰值容量分别构成规划与运行证据，框架支持也受版本和设备约束。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 数值精度与内存方法

### 混合精度与梯度缩放

混合精度让不同算子或状态采用适合的数值格式，以调整存储、计算和动态范围。梯度缩放放大损失对应的梯度，再在更新前反缩放；发现非有限梯度时可跳过更新并调整尺度。裁剪依赖未缩放的梯度尺度，累计边界和学习率计数也需反映真实有效更新。低精度是否可用由设备、算子和敏感数值路径共同决定。

[PyTorch 2.2.2：梯度缩放与溢出跳步](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/cuda/amp/grad_scaler.py#L50-L106) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 激活重算

激活重算在反向阶段重新求部分前向中间值，以额外计算换取较少的激活保存。重算区域的激活占比、重复计算和状态副作用决定取舍。PyTorch 2.2.2 的重入与非重入实现还在反向接口和梯度条件上不同；显式选择兼容实现只能说明功能条件，不能预先承诺固定的显存节省和吞吐提升。

[PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453)

## 训练状态与恢复

### 权重初始化与状态续训

模型权重只描述当前参数，有状态优化器、调度器、步数和精度缩放器还描述继续训练的更新条件。严格衔接进一步涉及随机状态、采样顺序和数据位置，因而“能载入权重”与“延续同一训练轨迹”是两个结论。框架提供的仅载入模型和跳过数据选项也有独立语义，不能按选项名称猜测保存范围。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 分片、移动平均与交互状态

分片参数、EMA 权重和强化学习的缓冲区或环境状态会扩展需要记录的训练状态集合。推理时选择 EMA 不意味着训练优化器已对应恢复，环境重置也可能改变交互轨迹。特征表、词表、归一化、拓扑或版本变化会影响兼容性，缺失状态的重启应作为新的分支解释。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 交互式训练的数据与更新关系

### on-policy 与 off-policy 组织

强化学习通过与环境交互获得数据，on-policy 更新依赖当前采样策略，off-policy 方法允许通过经验缓冲复用旧数据。环境 transitions、episode、采样批和梯度更新是不同计数，更新/采样比与策略同步影响训练条件。终止和时间截断对应的 bootstrap 语义不同，训练与评估的归一化状态也需区分。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [PyTorch 2.2.2：SGD 与动量公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/sgd.py#L99-L180)
- [PyTorch 2.2.2：AdamW 更新公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/adamw.py#L212-L277)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)
- [PyTorch 2.2.2：阶梯学习率衰减](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/lr_scheduler.py#L362-L408)
- [PyTorch 2.2.2：验证驱动学习率](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/lr_scheduler.py#L953-L1017)
- [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)
- [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177)
- [PyTorch 2.2.2：平方误差与归约](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L473-L563)
- [PyTorch 2.2.2：高斯负对数似然](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L301-L401)
- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [PyTorch 2.2.2：Dropout 随机正则化](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/dropout.py#L35-L67)
- [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)
- [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)
- [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)
- [PyTorch 2.2.2：批归一化与运行统计](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/batchnorm.py#L237-L289)
- [PyTorch 2.2.2：梯度缩放与溢出跳步](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/cuda/amp/grad_scaler.py#L50-L106)
- [PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453)

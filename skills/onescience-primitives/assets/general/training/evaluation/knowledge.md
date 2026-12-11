# 通用模型评价方法与泛化证据

综述分类、回归、概率和结构化任务中的指标含义、聚合单位与独立评价。评价方法测量特定输出和目标之间的关系；指标数值、可加载性与科学有效性具有不同的证明范围。这里不定义领域科学阈值。

## 分类评价

### 混淆矩阵、精确率与召回率

混淆矩阵描述预测类别和真实类别的对应，精确率以预测阳性为分母，召回率以真实阳性为分母。F1 以调和方式组合两者，不等于总体正确率；类别不均衡时只报 accuracy 可能掩盖少数类别失败。类别映射、阈值和空分母处理属于指标定义，不能在不同实现之间默认一致。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 排序评价与概率质量

ROC-AUC 与 PR 曲线描述随阈值变化的区分能力，概率对数损失则评价观测在预测分布下的合理性。较好的排序不意味着概率已校准，固定阈值下的表现也可能随基率变化。阈值和校准参数在开发数据选择后才能以独立数据确认，不能利用测试标签不断改动。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

## 连续目标评价

### 绝对误差与平方误差

MAE 按绝对残差线性增长，MSE 对较大残差施加更强惩罚，RMSE 把平方误差均值开方后恢复目标单位。它们对异常值和误差分布的敏感性不同；多组 RMSE 的平均通常不等于合并样本后计算的 RMSE。指标归约顺序和样本权重决定最终回答的问题。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 尺度、归一化与参考模型

不同目标的单位和幅度会影响误差数值，归一化误差和相对于参考的改进也依赖分母定义。零或近零参考量、常量目标和多输出权重会改变解释。训练目标经过变换时，原单位误差与变换空间误差可以并列报告，但不能当作同一个量进行直接排序。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)

## 概率与不确定性评价

### 分布评分与校准

概率负对数似然评价完整的指定分布形式，概率校准关注所报事件概率和实际频率的对应。高斯似然同时受均值误差与方差影响，能给出有限似然不等于分布假设正确。不同切片、概率区间和极端区域的校准可能不同，不能以整体平均掩盖条件失配。

[PyTorch 2.2.2：高斯负对数似然](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L301-L401) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 边际与联合结构

单变量概率或分位数只描述边际，不唯一规定多个位置或变量之间的联合依赖。需要完整场或轨迹的生成任务还涉及成员之间和成员内部的结构，点值误差无法覆盖全部质量。具体科学一致性由领域指标补充，通用评价只能明确边际产品与联合产品的差异。

[本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

## 统计单位与聚合

### 宏平均、微平均与分组加权

宏平均先算类别或组的分数再等权汇总，微平均先合并计数，因此会对类别频率产生不同响应。按记录等权也可能让记录较多的主体获得更大权重，而按主体等权回答另一个统计问题。共同报告样本数、独立单位数和权重定义，才能解释同一预测为什么得到不同总分。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 掩码、缺失预测与失败分母

有效掩码界定可评分的元素，缺失预测、空查询或推理失败则决定是否有被排除的困难样本。只对成功样本求平均可能高估系统整体能力；失败类型和数量应与总评估规模对应。不同方法若使用不同有效子集，其分数需要共同子集对照或分别限缩解释。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

## 泛化与适用域

### 域内独立与分组外推

同分布独立测试测量与训练抽样机制接近的新样本，分组测试则检查未见主体或来源的迁移。两者需要不同的独立性单位，随机按行划分可能把同主体信息泄漏到测试。全局效果与关键群组切片提供互补证据，样本稀少的切片不能据高波动分数作稳定结论。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 时间外推与条件变化

按时间排序的测试对应未来使用场景，条件变化还可能表现为输入范围、噪声或任务机制改变。独立时间段的结果只能支持其覆盖的变化条件；滑窗重叠和后验信息会破坏时间顺序的实际含义。域外声明需要事先定义的差异及独立样本，而非仅换一个数据集名称。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

## 结构化与交互任务评价

### 检索与重排

检索在固定查询、语料与相关性标注下评价返回候选，Recall@k 和 nDCG@k 关注不同的召回与排序性质。重排的可达效果受到候选生成器召回的上限约束，候选深度、并列处理和无标注查询会改变结果。向量维度或编码器变化后索引也需要对应，质量与索引、吞吐和延迟属于不同成本维度。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 视觉结构输出

检测评价依赖坐标恢复、类别映射和 IoU 匹配阈值，分割评价依赖掩码、提示和聚合方式。空目标与空预测的处理决定部分分母，分辨率变化也可能改变对齐误差。使用部署时不可获得的真值框或提示，评价的是有额外信息的条件任务，不能直接解释为部署能力。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 强化学习与环境协议

强化学习评价以固定环境、奖励、终止规则、策略动作方式和独立场景形成回报分布。episode 数、时间范围和 seed 决定观测量，奖励或截断规则改变会改变分数含义。训练中使用的观测/奖励归一化在评价时的状态也属于协议，因此回报提升不能脱离环境与采样条件解释。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 模型选择与联合验收

### 切片误差与样本组成

当总体指标是逐观测损失的加权均值，且切片互斥并覆盖全部样本时，可分解候选相对参照的变化：`Δ总体 = Σ p_g × Δ组内_g`。其中 `Δ组内_g` 是同一配对样本上的组内损失均值差，`p_g` 是该组占总权重的份额。先统一单位、mask、失败计数和配对分母。无有效观测的组标为未知，缺组内误差时只能报告有覆盖的分解。对 RMSE 等非线性指标可先分解其可加的平方损失，再按原定义还原。

固定开发观测的组内差值，把组权重在有依据的范围内变化，可检查总体收益会否翻转。这是组成敏感性分析，假定组内差值固定。若后续集合的组内差值也发生变化，分别报告实际变化和假设下的组成效应。分组、权重范围和不确定性由适用协议决定。

独立组之间的效应可能反转，即使汇总时各切片的组内差值方向一致。可按预设的独立组分别计算配对差值，并在适用时查看省去单组后的方向和效应范围。格点、近邻窗口、同一供体样本或同一轨迹上的帧通常共享误差来源。重复单位应与预期推广对象一致。覆盖少时报告敏感性及其限制，区间估计需要相应的独立单位。

### 开发选择与独立确认

训练和开发数据用于学习和选择，独立测试用于确认被选择的方案。评估器、数据、权重身份和适用域共同构成结果；best checkpoint 需要对应实际指标和文件。测试分数若反复用于调参，就不再保持同一次独立确认的含义。

联合条件的估计对象由候选权重、固定参照、数据角色、配对样本、指标单位与分母共同定义。候选开发失守后回退，参照在确认集上的成绩只验证最终交付模型。候选的确认差值保持未测。无有效观测的切片、未评分的候选和实际违反判据的候选应分别记录。留出独立性取决于样本和反馈的历史用途，同一数据的新运行身份不能消除既有曝光。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

### 质量、科学约束与资源

模型可加载证明产物的工程可用性，状态恢复证明部分续训能力，独立预测和科学护栏分别证明不同层次的有效性。单位、有限性与输出结构属于通用契约，守恒、有效结构和特定领域约束需要领域知识。质量、关键切片和成本同时存在时，验收规则应说明它们如何共同限制结论，不能用单个总分替代。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)
- [本地参考：特征预处理](../../tools/scikit_learn/references/preprocessing.md)
- [PyTorch 2.2.2：高斯负对数似然](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L301-L401)
- [本地参考：已存多尺度与条件生成综述](../../../climate/training/model-design/knowledge.md)
- [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

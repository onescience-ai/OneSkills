# 通用训练实验设计与结果解释

综述训练方法比较中的可识别问题、对照、预算、随机性与独立确认。实验设计决定结果能够支持哪一种解释；模型、训练更久和数据变化带来的效果不能在没有区分对照时归因到同一个技术因素。

## 实验问题与归因

### 单因素与组合改动

单因素比较保持其他条件尽量一致，使观察差异与某个改动对应；组合改动直接比较一个完整方案，但不能独立识别内部各组件贡献。数据增加、训练延长和容量增加都可能解释同一表面收益。可检验假设需要包含指标方向、适用样本和可能推翻解释的结果，不能只写“新方法更好”。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

### 组件消融与交互作用

消融移除或替换组件以观察完整系统的变化，回答的是该训练协议下的系统依赖，而非组件的普遍价值。移除后形状、任务能力或参数量变化会引入新的解释。多个因素可能互相补偿或协同，因此分别比较改动与组合有助于分析交互，证据不足时只能评价整体方案。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

## 基线与可比对照

### 简单基线与现有系统

简单基线提供任务中已可获得的信号水平，现有系统提供改动所针对的真实比较点。线性、树、简单序列模型等基线的价值在于可实现且与目标接口一致，不能为了显得新方法优秀而让基线训练不足。外部榜单只有在样本、目标、评估器和资源口径相容时才成为同一对照。

[本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 等容量与等训练条件

替换组件同时增加参数或训练量时，收益可能来自容量或优化预算。等容量对照与相同训练协议分别控制不同变量，二者都无法覆盖的差异应直接列为限制。冻结、低秩和全量微调的可训练参数、激活及所需状态不同，不能用单个参数计数替代全部成本条件。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

## 数据和预算控制

### 相同划分与折内拟合

不同方法使用相同的独立划分与折内预处理，可使差异更少受到数据抽样和泄漏的干扰。共享测试集使方法之间具备配对关系，但交叉验证各折训练集合重叠，折分数不能简单当作完全独立重复。分组、时间和随机协议针对不同泛化问题，不能只因为都叫交叉验证而横向排名。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

### 等更新、等样本与等成本

相同更新数控制优化进度的一种口径，相同样本或 token 数控制数据暴露量，等墙钟或设备时则控制资源。改变批量、输入长度、重算和架构后，这些口径可能不再一致。效率结论需要真实成本测量，短试跑只能限定当前规模的可行性；排队、初始化、评估和保存时间也影响端到端工期。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 随机性与重复

### 配对种子与重复训练

可比方案共享划分和种子，可用同一随机条件下的差值减少部分比较波动；独立重复则体现训练过程的不确定性。相同整数种子并不保证不同架构消耗相同随机序列，也不保证跨设备和版本逐位一致。重复次数与独立统计单位需要由目标差异和预算支持，不能把多个相关观测当成更多独立证据。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

### 数据加载与随机变换

多进程读取同时涉及采样生成器、基础种子、worker 内随机库与自定义初始化。固定模型初始化但改变数据轨迹，会把数据次序和增强差异混入方法比较。PyTorch 2.2.2 的 generator 同时参与随机采样与 worker 基础种子生成，表明随机性的控制范围大于模型本身。

[PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201) [PyTorch 2.2.2：worker 随机初始化顺序](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/_utils/worker.py#L222-L252)

## 超参选择与独立确认

### 开发集与嵌套交叉验证

开发集允许选择架构、超参和训练时点，最终测试则评价被选择的方案。重复在同一开发集上搜索会对其产生选择偏差；嵌套交叉验证以内层选择、外层评价整个选择过程，付出更多训练成本。外层结果不能再反馈为同一轮调参信号，否则独立确认的含义改变。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

### 冻结选择规则与权重身份

best checkpoint 由预定指标、方向、评估时点和并列规则确定，不能在结果出来后反复改变选择口径。指标值、训练步与具体权重文件需要对应，last checkpoint 只有在其本来就是选择结果时才能替代。权重可加载、可续训和独立性能达标是不同结论，选模规则本身也是协议的一部分。

同进度对照用于估计在共同更新数、样本量或成本处的干预差异。部署选点用于从协议允许的开发候选中选出可交付方案。两种用途同时存在时，预设共同观测点和各自的可选范围。部署选点将同一 checkpoint 的主目标及护栏一起过滤，再按预设规则排序。只记录指标的历史点可显示曾有可行区间，部署还需要对应权重。独立确认评价实际冻结的方案。

[既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

## 效应量、护栏与结果类型

### 配对变化与不确定性

总体均值只描述某种聚合下的中心，配对差值、各种子变化和关键切片表现进一步说明收益是否一致。样本或重复很少时，方向不一致会削弱推广结论，而不一定证明方法无效。质量、成本和科学护栏可能相互冲突，是否晋级必须对应事先定义的问题而非只挑一个改善指标。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)

### 负结果与技术失败

可比且完成的实验未达到预期，可为该协议下的负结果；依赖失败、代码错误、未执行或输出不可比没有测量到同一个科学命题。保留这些类型有助于区分失败机制、预算消耗和可用证据。只有单次配置的成功不能形成通用最佳实践，未完成的试验也不能充当反证。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)
- [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)
- [本地参考：监督学习算法](../../tools/scikit_learn/references/supervised_learning.md)
- [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)
- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [本地参考：Pipeline 与特征组合](../../tools/scikit_learn/references/pipelines_and_composition.md)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201)
- [PyTorch 2.2.2：worker 随机初始化顺序](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/_utils/worker.py#L222-L252)
- [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

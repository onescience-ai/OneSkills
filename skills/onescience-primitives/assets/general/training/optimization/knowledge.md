# 通用训练误差归因与模型调优

综述基线建立后的误差信号、可区分的干预、搜索方法与预算分配。调优的目标是形成有解释边界的改进证据；本篇的干预是技术候选，除非资料给出同协议对照，否则不作为已知收益。

## 瓶颈与误差归因

### 学习曲线与优化不足

训练和验证曲线随数据量或进度的变化，可为模型偏差、方差和优化不足提供线索。共同表现差并不唯一指向容量不足，训练改善而验证不改善也可能受到分布差异或评估口径影响。沿单个因素改变数据、训练预算或容量，能够比一次同时放大所有部分更清楚地限制解释。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

### 切片误差与覆盖缺口

总体平均把不同样本组的误差压缩在一起，关键切片退化可能来自覆盖不足、噪声、目标尺度或聚合权重。补样本、重采样和损失加权对应不同机制，不能从切片误差大直接推断最有效的干预。目标切片的改善还应与其他切片、独立性和总体成本一起解释。

[既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)

### 成本分解与工程瓶颈

峰值内存、数据等待、有效更新率、验证和保存开销可以分别限制训练。模型参数量不能单独解释激活峰值、优化器状态或预取内存；低设备利用率也可能来自数据与环境交互。可比较的真实成本与科学指标分列，才能区分速度改进、容量可行性和预测效果。

[既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 数据与目标干预

### 补覆盖、增强与重采样

补充独立数据扩展真实覆盖，标签保持增强扩大可见变化，重采样则改变已有样本的频率。它们对独立信息量和训练分布的影响不同，过多重复困难样本也可能增加对噪声的拟合。收益解释依赖保持确认集独立，不能把测试标签用于选择要补的样本后仍声称同一测试独立。

[既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

### 权重、归约与多目标调整

重新加权使训练更重视某些类别、变量或样本，改变归约可能修正有效元素权重不一致。前者通常改变目标偏好，后者有时只是恢复原本想实现的目标，归因时应区分。总损失的数值会随尺度定义变化，因此主要证据来自同口径的分项指标和非目标护栏。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177)

## 优化过程与结构容量

### 学习率、优化器与更新预算

学习率和更新预算决定给定参数化被优化的过程，优化器进一步改变历史状态与尺度适配。延长训练可以区分部分优化不足，但也增加成本与过拟合机会；更换优化器时原有超参未必可比。只有训练轨迹正常且评价可靠，结构改动的收益才容易与优化条件分开。

[PyTorch 2.2.2：SGD 与动量公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/sgd.py#L99-L180) [PyTorch 2.2.2：AdamW 更新公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/adamw.py#L212-L277) [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

### 局部组件与容量干预

增加宽度、深度或更换交互组件会同时改变表示与计算成本。局部与长程信号的具体缺陷可形成结构候选，但等容量、同数据和合适训练量的对照才能限制替代解释。改动候选应保留原模型作为可回退基线，不把一次较大模型的成功等同于组件机制成立。

[既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)

## 超参数搜索方法

### 网格搜索

网格搜索遍历离散候选组合，便于覆盖小规模且具有明确候选值的空间。候选数量随维度相乘，许多不敏感维度也会重复消耗训练预算。网格的密度和边界本身属于假设，搜索得到的最优项只在所测空间、协议与预算下成立。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

### 随机搜索

随机搜索从指定分布抽样超参，避免每一维必须使用相同的离散网格。它把预算分配到不同的参数组合，但效果受范围、尺度和条件参数定义影响。有限抽样没有保证找到全局最优，也不能忽略失败试验的资源成本和最终独立确认。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)

### 模型引导搜索

模型引导方法利用已有试验的结果决定后续候选，适合单次评估较昂贵且搜索空间能够被合理表达的情况。它依赖可比较的目标观测，噪声、失败类型和条件参数都会影响选择。试验中间值与最终指标并非天然同义，搜索器提出的候选仍需真实训练与独立证据支持。

[既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

## 搜索预算与低保真筛选

### 逐次减半与早期剪枝

逐次减半以较小资源评价较多候选，再把预算集中到保留者；剪枝根据可比较的中间信号停止部分试验。它们节省的是原本会用于候选后期的资源，同时可能错过起步慢但最终更好的方案。数据子集、更新步数或分辨率作为低保真时，需要检验是否保留有用的候选排序。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

### 独立复核与预算保留

探索预算用于形成候选，独立复核用于检查被选方案的效果是否仍成立，失败重试与工程调试也会占用总成本。全部预算用于试更多候选会削弱确认能力；多随机性与关键切片的结果提供稳定性证据。不同成本口径下的方案可以分别比较，但不能把等更新结果解释为等算力最优。

[既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

## 训练效率干预

### 批量、精度与重算

微批、累积、混合精度和激活重算分别改变激活驻留、更新组织、数值范围和重复计算。它们可以组合，却可能改变批统计、目标分母或算子路径，因此效率比较仍需要对齐有效更新及评价条件。实际峰值内存和吞吐才证明对应设备上的效果，理论减少存储不保证端到端加速。

[PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453) [PyTorch 2.2.2：梯度缩放与溢出跳步](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/cuda/amp/grad_scaler.py#L50-L106) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 数据流与评估开销

并行读取和预取调整数据等待，验证与保存频率影响可用于更新的墙钟比例。过密评估增加开销，过稀评估可能错过既定的选择时点；二者都改变实际训练协议。流式分片的重复或丢样也会伪造吞吐提升，因此效率结论应保持样本语义和实际消费量相容。

[PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201) [PyTorch 2.2.2：可迭代数据与 worker 分片](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataset.py#L75-L91) [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

## 结果判断与下一步选择

### 切片效果与总体护栏同时适用

先为同一参照、同一候选 checkpoint 和同一开发角色约定晋级规则。按协议过滤护栏失守或证据不足的候选，再对合格候选按主目标排序。检查点与对应观测共同保存。没有合格候选时，可先复用已有配对预测补证，再判断是否值得追加一个能改变决策的对照。

若候选改善目标切片但常见切片退化，尝试从切片组内误差、组成变化和样本覆盖判断风险。可检验的单因素干预包括改动同一损失项的权重或加入针对非目标组的保护项，选择时结合证据、允许变化和成本。对照固定数据、参照和有效更新口径。开发后预留独立确认成本，揭盲后形成的改法需要新的独立证据。

### 晋级与补对照

主指标改善、护栏稳定且成本可接受的候选具备进一步独立确认的理由。方向随种子或切片变化时，补能区分解释的对照通常比继续放大同一配置更有信息。没有明确归因也可以保留有效组合，但结论应限于组合表现，而不宣称所有组件都独立受益。

干预诊断同时检查执行是否生效、实际作用量是否沿预期方向，以及目标与护栏如何响应。作用量可用输出变化、有效样本权重、损失分项或触及约束的频次表示。作用量偏离预期时，先检查实现、目标权衡或可用信号。方向符合预期但非目标组退化时，先定位代价发生在哪里、是否随组成或独立组改变。将尚不能区分的解释写成预测不同结果的最小对照，优先复用已有预测或训练轨迹。单一配置的结果限定在其已检验强度和数据范围。

[既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

### 回退、停止与负结果

基线退化、科学护栏不满足、预算到限或当前假设没有增量证据时，保留原方案和已有结果具有可解释价值。可比负结果能够缩小某个协议下的候选范围，工程失败和未执行则不能替代性能反证。停止条件不是统一的提升阈值，而是研究目标、证据强度与剩余预算共同约束的决策。

[既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)
- [既有评估知识所引的指标与聚合资料](https://scikit-learn.org/1.7/modules/model_evaluation.html)
- [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [PyTorch 2.2.2：交叉熵与类别权重](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/loss.py#L1037-L1177)
- [PyTorch 2.2.2：SGD 与动量公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/sgd.py#L99-L180)
- [PyTorch 2.2.2：AdamW 更新公式](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/optim/adamw.py#L212-L277)
- [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)
- [PyTorch 2.2.2：仿射层与参数形状](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/linear.py#L49-L82)
- [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)
- [PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453)
- [PyTorch 2.2.2：梯度缩放与溢出跳步](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/cuda/amp/grad_scaler.py#L50-L106)
- [PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201)
- [PyTorch 2.2.2：可迭代数据与 worker 分片](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataset.py#L75-L91)

# 通用训练现象、机制与诊断经验

按训练异常涉及的机制总结现象、竞争解释和辨别依据。下列内容来自框架实现及已存训练资料，属于可迁移的诊断知识；没有相应日志和对照时，候选原因不作为已复现根因，补救动作也不作为已经证实的修复。

## 非有限损失与梯度

### 输入与目标有效性

损失在参数更新之前就出现非有限值，可能来自输入异常、非法目标、空掩码或数值不稳定的前向运算。总损失是多个路径的汇总，逐分项和首个失败批次比最后一个异常值更能区分原因。标签越界、单位错误和无效分母属于数据或目标语义问题，降低学习率不能修复这些前提。

[既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 混合精度溢出与缩放跳步

低精度的动态范围和梯度缩放因子共同影响溢出。GradScaler 会检查非有限梯度并可能跳过参数更新，因此前向次数不等于有效更新次数。相同输入与初始状态下的更高精度对照有助于定位数值敏感性，但仅一次高精度成功不能排除数据异常或更新规模的影响。

[PyTorch 2.2.2：梯度缩放与溢出跳步](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/cuda/amp/grad_scaler.py#L50-L106) [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html)

### 稳定计算与尺度控制

目标量纲、损失归约和多项权重可以把梯度尺度推到不适合当前精度或步幅的范围。数值稳定实现与合理的归约先修复运算含义，梯度裁剪或减小更新幅度则控制后续参数变化。两类干预作用位置不同；用裁剪掩盖错误目标会让训练表面有限而任务语义仍不成立。

[既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 梯度传播与参数更新异常

### 断图、冻结与无效更新

参数未变化可能来自冻结、未进入目标路径、梯度被切断、优化器未包含相应参数，或缩放器跳过了更新。张量存在梯度和目标参数确实更新并非同一观测。分支改造、预测头替换和重算接口变化会改变路径，因此检查某一层的梯度不足以证明整个训练链正常。

[既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453)

### 梯度增长、衰减与裁剪

深层组合和循环传播会改变梯度的幅度，门控、残差或归一化提供不同的信息与梯度路径。裁剪限制更新所用梯度的范数或元素值，属于控制幅度的方法，不直接修复表示不足和错误监督。混合精度下先反缩放再裁剪才保留预期阈值语义，阈值本身取决于模型和目标。

[PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664) [PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html)

## 收敛与泛化轨迹异常

### 训练与验证共同欠佳

训练和验证误差都高，可以对应优化未充分、特征信号不足、标签或目标错误，以及容量约束。学习曲线随数据量、进度或容量的变化提供区分信号，但相同表象不唯一确定根因。先确定目标与基线可比，才能解释延长训练、改变优化器和扩大模型这几类不同干预。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)

### 训练改善而验证退化

训练拟合改善而验证退化与过拟合一致，也可能受到数据分布变化、预处理失配、泄漏修复或评价口径差异影响。正则、增强和更多有效训练数据针对不同原因，不能把任一变化当作通用恢复手段。对同一样本的变换与预测语义核对，以及独立切片的变化，有助于限定解释。

[本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md) [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html) [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)

## 内存与吞吐异常

### 激活、模型状态与分配阶段

激活内存通常随输入规模和微批变化，参数、梯度及优化器状态则与模型和更新方法相关。前向、反向、第一次优化器更新和保存时的峰值可能来自不同驻留对象，因此“模型参数能放下”不证明完整训练能运行。主机内存还承载 worker、预取和数据缓存，与设备显存不足需要分开归因。

[既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer) [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html)

### 微批、累积与重算的取舍

减小微批主要降低单次前向激活，累积保留较大名义更新，重算则减少保存激活并增加重复计算。三者影响内存的不同组成，也可能改变批统计、负例可见范围和吞吐。一次训练得以继续说明当前资源条件可行，不足以证明目标等价、长期稳定或泛化改善。

[PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453) [PyTorch 2.2.2：批归一化与运行统计](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/batchnorm.py#L237-L289) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### 数据等待与运行恢复

预取、并行读取和环境采样可能限制设备利用率，单纯增大模型并不解决这些等待。真实吞吐需要区分数据准备、初始化、更新、验证和保存；依赖错误、业务代码失败、超时和抢占也属于不同恢复条件。作业状态及重复提交防护属于 Runtime 契约，这里只保留其对结果解释与数据轨迹的影响。

[PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201) [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

## 状态恢复与随机性异常

### 权重恢复与更新状态错位

恢复后曲线突变可能来自只载入权重、优化器或调度器状态错配、步数含义变化、归一化差异及数据位置变化。模型可重载只证明参数文件可用，不能证明下一次更新延续原轨迹。缺失状态会使重启形成新的训练分支，不能靠重命名为续训消除其影响。

[既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html) [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)

### worker 与采样状态漂移

模型种子固定并不完全控制数据轨迹。采样生成器、worker 数、各进程随机初始化和自定义变换共同影响样本顺序及增强。PyTorch 2.2.2 在调用自定义初始化之前设置部分随机库的状态，但用户自建生成器和初始化后的修改仍独立存在；改变 worker 配置不保证逐位复现。

[PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201) [PyTorch 2.2.2：worker 随机初始化顺序](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/_utils/worker.py#L222-L252) [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

## 激活重算与实现等价性

### 前向与重算的状态差异

激活重算依赖反向重新调用函数时与原前向具有相容语义。全局状态、条件分支或副作用若改变调用结果，可能产生报错或错误梯度。重入和非重入实现对梯度路径的支持不同，因此重算是执行方式的改变，需要与数值精度、随机性和模型状态一起理解。

[PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453)

### 元数据检查与数值对照

PyTorch 2.2.2 非重入重算的默认检查只比较张量形状、类型和设备，不比较全部数值；检查通过不能证明梯度等价。debug 轨迹提供原前向与重算的算子线索，固定输入、权重和随机状态下的损失与梯度对照则提供另一层证据。接口诊断、数值一致性和科研指标验收具有不同证明范围。

[PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453) [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html)

## 参考来源

本地框架源码支持实现机制，仓库已存参考与综述支持对应的方法整理；“既有…所引”表示沿用前次知识的出处，本轮没有重新取得那些上游全文。没有同协议实测依据时，本文不作统一排名或收益承诺。

- [既有诊断知识所引的 AMP 与恢复资料](https://docs.pytorch.org/docs/2.7/notes/amp_examples.html)
- [既有数据知识所引的划分与泄漏资料](https://scikit-learn.org/1.7/common_pitfalls.html)
- [既有训练知识所引的 Trainer 与更新约定](https://huggingface.co/docs/transformers/v4.57.1/en/main_classes/trainer)
- [PyTorch 2.2.2：梯度缩放与溢出跳步](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/cuda/amp/grad_scaler.py#L50-L106)
- [PyTorch 2.2.2：激活重算与反向接口](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/checkpoint.py#L353-L453)
- [PyTorch 2.2.2：LSTM 门与状态更新](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/rnn.py#L598-L664)
- [PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767)
- [本地参考：评价、验证与搜索方法](../../tools/scikit_learn/references/model_evaluation.md)
- [既有调优知识所引的搜索与剪枝资料](https://optuna.readthedocs.io/en/v4.5.0/tutorial/10_key_features/003_efficient_optimization_algorithms.html)
- [PyTorch 2.2.2：批归一化与运行统计](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/batchnorm.py#L237-L289)
- [PyTorch 2.2.2：随机生成器、worker 与尾批](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/dataloader.py#L163-L201)
- [PyTorch 2.2.2：worker 随机初始化顺序](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/utils/data/_utils/worker.py#L222-L252)
- [既有实验设计所引的独立确认资料](https://scikit-learn.org/1.7/auto_examples/model_selection/plot_nested_cross_validation_iris.html)

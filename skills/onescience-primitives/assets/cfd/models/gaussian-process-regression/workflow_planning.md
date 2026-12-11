# description

以 GPyTorch 精确高斯过程做标量回归，GPPLUS 扩展分类变量嵌入和可配置均值。

# when_to_use

数值特征使用 GPR，包含类别列的设计空间使用 GPPLUS。检查同一类别编码在训练和推断中保持稳定。

# inputs

训练设计矩阵与标量观测，GPPLUS 还接收类别列配置。

`GPR.forward` 的形参包括 `x`。`src/onescience/models/GPs/gpregression.py:119`

# outputs

forward 给出多元正态分布，predict 提供预测均值及可选标准差。

`GPR.forward` 的源码返回分支包括 `MultivariateNormal(mean_x, covar_x)`。`src/onescience/models/GPs/gpregression.py:119`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 连续变量任务可使用 GPR。混合连续和类别设计变量时选择 GPPLUS，并检查目标归一化和含噪预测的设置。
3. 用少量训练点对照 predict 的均值和标准差，并分开检验加入观测噪声和只读潜在均值两种结果。

# constraints

保留数值变量与类别变量的索引以及训练观测的标准化。预测分布与观测似然的噪声含义要区分。

- `GPR` 构造阶段条件 `not torch.is_tensor(train_x)` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`
- `GPR` 构造阶段条件 `not torch.is_tensor(train_y)` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`
- `GPR` 构造阶段条件 `train_x.shape[0] != train_y.shape[0]` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`

# next_phase_recommendation

更改类别列或核函数前，记录设计矩阵的列顺序。更改目标归一化时，在物理量尺度上再计算指标。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`GPR.forward` 的形参包括 `x`。`src/onescience/models/GPs/gpregression.py:119`

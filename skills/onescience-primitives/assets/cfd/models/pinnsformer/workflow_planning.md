# description

提供时空坐标版 PINNsformer 和 PINNs、FLS、QRes 基线，包含一维及二维变体。

# when_to_use

具备可微坐标与物理约束时选对应的一维或二维实现。采样和初边值处理由上游定义。

# inputs

按一维或二维实现组织的时空坐标，模型学习点值或时间片段上的物理场。

`PINNsformer1D.forward` 的形参包括 `x`、`t`。`src/onescience/models/pinnsformer/pinnsformer.py:113`

# outputs

预测物理场，边界和 PDE 残差由外部训练步骤计算。

`PINNsformer1D.forward` 的源码返回分支包括 `output`。`src/onescience/models/pinnsformer/pinnsformer.py:113`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 确认坐标可微、时间序列组织及初边值条件，分别核对数据项和方程残差。
3. 先验证一个解析函数或简化 PDE 的坐标导数，再比较预测、边界与残差项。

# constraints

训练流程负责构造时间序列、配点、初边界条件及 PDE 残差。残差计算需要保留相应坐标的梯度。

# next_phase_recommendation

更换时空坐标组织或 PDE 时复核自动微分轴、初边界样本和时间片设置。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`PINNsformer1D.forward` 的形参包括 `x`、`t`。`src/onescience/models/pinnsformer/pinnsformer.py:113`

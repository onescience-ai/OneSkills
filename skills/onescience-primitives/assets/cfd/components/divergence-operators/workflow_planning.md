# description

使用自动微分、有限差分、有限体积或 Fourier 求散度。

# when_to_use

规则网格上比较差分、Fourier 与守恒路线；连续坐标上使用自动微分时向量场须真实连接到坐标图。

# inputs

向量场或可微坐标，有限体积入口使用规则网格上的通量计算。

`AutogradDivergence.forward` 的形参包括 `v`、`coords`。`src/onescience/modules/divergence/autograd_div.py:24`

# outputs

每个位置的标量散度场。

`AutogradDivergence.forward` 的源码返回分支包括 `div`。`src/onescience/modules/divergence/autograd_div.py:24`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 先用解析向量场验证散度。有限体积路线额外对比边界总通量和域内积分。
3. 先对照常量向量场和已知散度的线性场，有限体积路线增验体积加权的积分和边界通量。

# constraints

核对向量分量轴和实际网格度量。有限体积按通量、面法向、面积及体积组织输入。

- `AutogradDivergence.forward` 条件 `not coords.requires_grad` 成立时抛出 `RuntimeError`。`src/onescience/modules/divergence/autograd_div.py:24`
- `AutogradDivergence.forward` 条件 `v.shape[-1] != dim` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/autograd_div.py:24`
- `FiniteDifferenceDivergence.forward` 条件 `spatial_ndim < 1` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_difference_div.py:42`

# next_phase_recommendation

向量分量与导数轴一一对应。网格各轴间距与变量量纲需要设置清楚。

# fallback

规则栅格需要守恒通量时选有限体积。周期谱场用 Fourier，也可用解析散度复核差分。

入口不匹配时，从首个失败形参或字段追到实际实现。`AutogradDivergence.forward` 的形参包括 `v`、`coords`。`src/onescience/modules/divergence/autograd_div.py:24`

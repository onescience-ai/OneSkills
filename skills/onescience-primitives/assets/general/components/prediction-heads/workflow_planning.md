# description

将模型特征映射到场值、分布参数或任务输出。

# when_to_use

选择 `BernoulliGammaHead`, `GaussianOutputHead`, `MaskedMSAHead`, `UNetHead1D`, `UNetHead2D` 所属实现时，需要按任务数据和预期输出核对下列条件。

根据目标任务匹配头，再检查概率参数语义与有效范围。

# inputs

骨干特征，输出头构造参数决定目标宽度或分布通道。

`BernoulliGammaHead.forward` 的形参包括 `features`。`src/onescience/modules/head/bernoulli_gamma_head.py:71`

# outputs

任务预测或概率分布参数。

`BernoulliGammaHead.forward` 的源码返回分支包括 元组 `(wet_logits, F.softplus(raw_shape) + self.min_shape, F.softplus(raw_rate) + self.min_rate)`。`src/onescience/modules/head/bernoulli_gamma_head.py:71`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 根据目标任务匹配头，再检查概率参数语义与有效范围。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

从任务目标确认输出语义。概率头的参数按所用分布解释。

- `BernoulliGammaHead` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `BernoulliGammaHead` 构造阶段条件 `isinstance(spatial_dims, bool) or not isinstance(spatial_dims, int) or spatial_dims not in (0, 1, 2, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `BernoulliGammaHead` 构造阶段条件 `not math.isfinite(value) or value <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`BernoulliGammaHead.forward` 的形参包括 `features`。`src/onescience/modules/head/bernoulli_gamma_head.py:71`

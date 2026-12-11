# description

通用层包括线性、卷积、采样、变换与激活。

# when_to_use

选择 `Identity`, `Stan`, `SquarePlus`, `DoubleConv`, `Down` 所属实现时，需要按任务数据和预期输出核对下列条件。

按实际依赖选择实现，先校验通道和空间轴，再验证缩放或插值误差。

# inputs

各卷积、谱、归一化、插值或激活实现定义的特征张量。

`Identity.forward` 的形参包括 `x`。`src/onescience/modules/layer/activations.py:16`

# outputs

层级变换后的特征、频谱或插值结果。

`Identity.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/activations.py:16`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 按实际依赖选择实现，先校验通道和空间轴，再验证缩放或插值误差。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

根据对应接口组织张量，核对特征轴、内核、归一化和后端。

- `Stan.forward` 条件 `x.shape[-1] != self.beta.shape[-1]` 成立时抛出 `ValueError`。`src/onescience/modules/layer/activations.py:40`
- `FourBodyInteraction` 构造阶段条件 `channels < 1 or hidden < 1` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:68`
- `FourBodyInteraction.forward` 条件 `edge_features.ndim != 2 or edge_features.shape[1] != self.channels` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:89`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`Identity.forward` 的形参包括 `x`。`src/onescience/modules/layer/activations.py:16`

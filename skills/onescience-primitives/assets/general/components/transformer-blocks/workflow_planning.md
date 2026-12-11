# description

谱块、窗口、物理注意力、状态和气象专用 Transformer 块。

# when_to_use

选择 `NeuralSpectralBlock1D`, `NeuralSpectralBlock2D`, `NeuralSpectralBlock3D`, `SwinTransformerBlock`, `window_partition` 所属实现时，需要按任务数据和预期输出核对下列条件。

按空间维度和特征布局选择块，先验证掩码及窗口，再校验分区交接。

# inputs

序列、网格或点特征和具体块规定的窗口、mask 或条件。

`NeuralSpectralBlock1D.forward` 的形参包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:130`

# outputs

更新后的 token 和部分块的辅助量。

`NeuralSpectralBlock1D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:130`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 按空间维度和特征布局选择块，先验证掩码及窗口，再校验分区交接。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

依照模块的序列布局构造 mask，并在分布式变体中对齐通信和窗口拆分。

- `SwinTransformerBlock` 构造阶段断言 `0 <= self.shift_size < self.window_size`。`src/onescience/modules/transformer/SwinTransformerBlock.py:23`
- `SwinTransformerBlock.forward` 断言 `L == H * W`。`src/onescience/modules/transformer/SwinTransformerBlock.py:156`
- `Transolver_block` 构造阶段条件 `geotype not in _GEOTYPE_TO_ATTN_STYLE` 成立时抛出 `ValueError`。`src/onescience/modules/transformer/Transolver_block.py:12`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`NeuralSpectralBlock1D.forward` 的形参包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:130`

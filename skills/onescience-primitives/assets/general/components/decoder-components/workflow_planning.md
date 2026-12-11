# description

按网格、图或条件神经场恢复输出特征。

# when_to_use

选择 `GraphViTDecoder`, `UNetDecoder1D`, `UNetDecoder2D`, `UNetDecoder3D` 所属实现时，需要按任务数据和预期输出核对下列条件。

确定与编码器配套的索引和跳连，再校验输出布局与目标数据。

# inputs

编码特征、跳连、坐标或边索引，随网格、图解码器变化。

`GraphViTDecoder.forward` 的形参包括 `W`、`V`、`clusters`、`positional_encoding`、`edges`、`E`。`src/onescience/modules/decoder/graphvit_decoder.py:47`

# outputs

恢复后的网格或节点任务表示。

`GraphViTDecoder.forward` 的源码返回分支包括 `final_state`。`src/onescience/modules/decoder/graphvit_decoder.py:47`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 确定与编码器配套的索引和跳连，再校验输出布局与目标数据。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

恢复布局必须与对应编码器的索引、跳连、坐标或 patch 定义一致。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`GraphViTDecoder.forward` 的形参包括 `W`、`V`、`clusters`、`positional_encoding`、`edges`、`E`。`src/onescience/modules/decoder/graphvit_decoder.py:47`

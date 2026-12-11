# description

Stormer 的变量与时间条件编码、Transformer、预测头和工具。

# when_to_use

选择 `MemEffAttention`, `PatchEmbed`, `StormerWeatherEmbedding`, `StormerTimestepEmbedder`, `trunc_normal_` 所属实现时，需要按任务数据和预期输出核对下列条件。

核对变量、patch 与时间单位，比较不同预报时效的输出。

# inputs

天气 token、变量标识、lead time 或模型规定的条件。

`MemEffAttention.forward` 的形参包括 `x`、`attn_bias`。`src/onescience/modules/attention/stormerattention.py:83`

# outputs

变量嵌入、条件编码、Transformer 结果或预测头输出。

`MemEffAttention.forward` 的源码返回分支包括 `x`。`src/onescience/modules/attention/stormerattention.py:83`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 核对变量、patch 与时间单位，比较不同预报时效的输出。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

配对使用气象变量表、归一化、lead time 和模型网格。

- `get_1d_sincos_pos_embed_from_grid` 断言 `embed_dim % 2 == 0`。`src/onescience/modules/func_utils/stormer_utils.py:90`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`MemEffAttention.forward` 的形参包括 `x`、`attn_bias`。`src/onescience/modules/attention/stormerattention.py:83`

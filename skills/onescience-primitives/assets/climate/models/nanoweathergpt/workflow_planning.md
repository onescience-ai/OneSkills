# description

NanoWeatherGPT 以 (B,T) 整数 token 为输入。forward 返回 (logits, loss)，targets 缺省时 loss 为 None。

# when_to_use

天气数据已经编码为离散 token 时使用。模型前向与自回归生成使用相同词表和上下文定义。

# inputs

形状 (B,T) 的整数 token，可选同形目标 token。

`NanoWeatherGPT.forward` 的形参包括 `idx`、`targets`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`

# outputs

返回 logits 与 loss，缺少 targets 时 loss 为 None。

`NanoWeatherGPT.forward` 的源码返回分支包括 元组 `(logits, loss)`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先验证数据到 token、token 到天气场的往返，再以固定条件测试多步生成和最大上下文。
3. 先检查 idx 和 targets 的 (B,T) 与 token 组装，确认无标签时 loss 为 None，后续再检查反量化场和多步结果。

# constraints

词表、位置长度和天气数据的离散化须配套。T 上限由 config.block_size 决定。单步指标和闭环 rollout 分开评估。

- `NanoWeatherGPT.forward` 断言 `T <= self.config.block_size`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`

# next_phase_recommendation

改最大上下文会影响位置嵌入与裁剪。添加变量或更换量化时须重新匹配词表和数据编解码。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`NanoWeatherGPT.forward` 的形参包括 `idx`、`targets`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`

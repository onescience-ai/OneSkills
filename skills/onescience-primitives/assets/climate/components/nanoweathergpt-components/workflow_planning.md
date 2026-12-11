# description

NanoWeatherGPT 的注意力、MLP、Transformer 块和气象辅助接口。

# when_to_use

选择 `NanoWeatherGPTAttention`, `init_weights`, `NanoWeatherGPTMlp`, `NanoWeatherGPTBlock` 所属实现时，需要按任务数据和预期输出核对下列条件。

使用相同模型宽度和序列长度检查自回归掩码，再校验预测步。

# inputs

气象离散 token 表征及 Transformer 配置。

`NanoWeatherGPTAttention.forward` 的形参包括 `x`。`src/onescience/modules/attention/nanoweathergptattention.py:41`

# outputs

注意力、MLP、块输出或气象辅助数据。

`NanoWeatherGPTAttention.forward` 的源码返回分支包括 `self.resid_drop(self.c_proj(y))`。`src/onescience/modules/attention/nanoweathergptattention.py:41`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 使用相同模型宽度和序列长度检查自回归掩码，再校验预测步。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

用模型元数据对齐时间、patch 和通道布局。

- `NanoWeatherGPTAttention` 构造阶段断言 `config.n_embd % config.n_head == 0`。`src/onescience/modules/attention/nanoweathergptattention.py:19`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`NanoWeatherGPTAttention.forward` 的形参包括 `x`。`src/onescience/modules/attention/nanoweathergptattention.py:41`

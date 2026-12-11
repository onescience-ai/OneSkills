# description

通过 Batch 接收地表、高空和静态变量，使用多层 Perceiver 编解码器与 3D Swin 主干推进天气场。

# when_to_use

已有对应地表、高空和静态场的历史 Batch 时使用 AuroraOneScience。按目标变量和层数选择匹配的模型配置。

# inputs

Batch 包含地表变量、高空变量、静态场和坐标、气压层及预报时间元数据。

`AuroraOneScience.forward` 的形参包括 `inputs`、`times`、`static_vars`、`lat`、`lon`、`return_batch`。`src/onescience/models/aurora/aurora.py:373`

# outputs

返回续推后的 Batch，保留变量结构和相应时间元数据。

`AuroraOneScience.forward` 的源码返回分支包括 `prediction if return_batch else self.batch_to_tensor(prediction)`。`src/onescience/models/aurora/aurora.py:373`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先检查配置支持的变量和压力层，再用一批历史场检验单步时间推进，最后验证所需时效的 rollout。
3. 检查 rollout 每步元数据和预报时刻递增，记录有效层数和输出变量，与对应参考时效比较。

# constraints

输入变量、气压层、历史帧和坐标来自同一批次契约。逐步预报时保留批次元数据与时间推进。

- `AuroraOneScience` 构造阶段条件 `self.channel_order != DEFAULT_ERA5_CHANNEL_ORDER` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:162`
- `AuroraOneScience` 构造阶段条件 `self.atmos_levels != AURORA_LEVELS` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:162`
- `AuroraOneScience` 构造阶段条件 `checkpoint_path is None` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:162`

# next_phase_recommendation

更改变量或压力层前核对嵌入、标准化和解码读出是否同时支持。更改 rollout 步数时额外比较一步与闭环结果。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`AuroraOneScience.forward` 的形参包括 `inputs`、`times`、`static_vars`、`lat`、`lon`、`return_batch`。`src/onescience/models/aurora/aurora.py:373`

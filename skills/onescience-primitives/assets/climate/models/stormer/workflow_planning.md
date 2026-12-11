# description

Stormer 把多变量天气场嵌入 token，以 lead time 条件化 Transformer 并还原到格点场。

# when_to_use

支持按 lead time 处理格点天气预报。变量名称、通道顺序和时间单位应采用配套配置。

# inputs

输入天气场 x、按通道排列的 variables 和时间间隔 time_interval。

`Stormer.forward` 的形参包括 `x`、`variables`、`time_interval`、`use_checkpoint`。`src/onescience/models/stormer/stormer.py:168`

# outputs

按原生变量顺序恢复的格点预测。

`Stormer.forward` 的源码返回分支包括 `x`。`src/onescience/models/stormer/stormer.py:168`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先核对通道顺序、网格 patch 和时间单位，再比较固定时效策略和闭环 rollout。
3. 用固定样本对照各时效的输出变量，在闭环评估中保留单步准确度。

# constraints

校对变量列表、网格 patch 和时间单位。模型输出的含义取决于配套数据处理与目标定义。

# next_phase_recommendation

变更 patch 尺寸、变量集或时效条件时同步检查输入嵌入和格点恢复。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`Stormer.forward` 的形参包括 `x`、`variables`、`time_interval`、`use_checkpoint`。`src/onescience/models/stormer/stormer.py:168`

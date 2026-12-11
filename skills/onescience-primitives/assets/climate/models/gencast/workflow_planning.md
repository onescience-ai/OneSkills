# description

GenCast 以气象图网络做条件概率预报，使用扩散采样获得多个未来成员。

# when_to_use

需要集合预报且具备同一时效的驱动变量和目标模板时使用。选型时保留空间标签和时间坐标。

# inputs

时空输入、目标模板和驱动变量，调用层还提供参数、状态与随机键。

`GenCastModel.predict` 的形参包括 `params`、`state`、`rng`、`inputs`、`targets_template`、`forcings`。`src/onescience/models/gencast/gencast.py:326`

# outputs

带坐标标签的概率预报成员，逐步接口还返回状态。

`GenCastModel.predict` 的源码返回分支包括 `self.forward_fn.apply(params, state, rng, inputs, targets_template, forcings)`。`src/onescience/models/gencast/gencast.py:326`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先用模板确认变量、经纬度和时效对齐，再检验集合统计和校准。
3. 用固定目标模板检查输出成员和坐标。报告单点误差、地域统计及能够体现集合离散度的指标。

# constraints

保留标准化统计、预报驱动字段以及坐标标签。回归得分和集合校准应分别验证。

- `GenCastModel` 构造阶段条件 `self.precision not in ('bfloat16', 'float32')` 成立时抛出 `ValueError`。`src/onescience/models/gencast/gencast.py:165`
- `GenCastModel.predict_stepwise` 条件 `self.precision != 'float32'` 成立时抛出 `ValueError`。`src/onescience/models/gencast/gencast.py:339`

# next_phase_recommendation

改变变量集合或时间跨度时重建模板和驱动输入。固定随机键可帮助对照实现路径，但评估集合需记录成员组织。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`GenCastModel.predict` 的形参包括 `params`、`state`、`rng`、`inputs`、`targets_template`、`forcings`。`src/onescience/models/gencast/gencast.py:326`

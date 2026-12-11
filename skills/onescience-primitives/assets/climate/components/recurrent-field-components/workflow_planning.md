# description

卷积循环单元、时空 LSTM、轨迹 GRU 和约束循环组件。

# when_to_use

在多个时间步按问题所需选择卷积门控、轨迹或时空状态组件。每批需明确初始隐状态及历史分段。

# inputs

按时间组织的空间输入和按实现初始化的循环状态。

`ConvLSTMCell.forward` 的形参包括 `x`、`state`。`src/onescience/modules/rnn/convlstm.py:42`

# outputs

时序预测特征或下一个隐状态。

`ConvLSTMCell.forward` 的源码返回分支包括 元组 `(next_hidden, next_cell)`。`src/onescience/modules/rnn/convlstm.py:42`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 对齐时间步和隐状态形状，先检查单步再跑多步。
3. 先验证一次更新的状态形状，然后按同一状态传递方式检查多步序列。记录独立样本是否重置循环状态。

# constraints

核对时间轴、隐状态初始化及递推顺序。

- `ConvLSTMCell` 构造阶段条件 `kernel_size % 2 == 0` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:14`
- `ConvLSTMCell.forward` 条件 `x.ndim != 4 or x.shape[1] != self.input_channels` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:42`
- `ConvLSTMCell.forward` 条件 `len(state) != 2` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:42`

# next_phase_recommendation

不同循环单元的状态 tuple 与字段不能共用。时间维和通道维取决于具体模块。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`ConvLSTMCell.forward` 的形参包括 `x`、`state`。`src/onescience/modules/rnn/convlstm.py:42`

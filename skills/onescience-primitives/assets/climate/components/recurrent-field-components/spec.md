# component_info

卷积循环单元、时空 LSTM、轨迹 GRU 和约束循环组件。

实现入口包括 `ConvLSTMCell`, `ConvLSTM`, `MCLSTMCell`, `MIMBlock`, `OneRNN`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

对齐时间步和隐状态形状，先检查单步再跑多步。

- `ConvLSTMCell.forward` 调用的对象成员包括 `gates`。`src/onescience/modules/rnn/convlstm.py:42`
- `MCLSTMCell.forward` 调用的对象成员包括 `input_gate(gates).softmax`、`input_gate`、`redistribution_gate`、`output_gate(gates).sigmoid`、`output_gate`。`src/onescience/modules/rnn/mclstm.py:44`
- `MIMBlock.forward` 调用的对象成员包括 `nonstationary`、`stationary`、`input_gates(x).chunk`、`input_gates`、`hidden_gates(hidden).chunk`、`hidden_gates`、`memory_gates(memory).chunk`、`memory_gates`、`cell_output`。`src/onescience/modules/rnn/mim.py:159`
- `OneRNN.forward` 调用的对象成员包括 `rnn`。`src/onescience/modules/rnn/onernn.py:21`
- `SpatioTemporalLSTMCell.forward` 调用的对象成员包括 `input_gates(x).chunk`、`input_gates`、`hidden_gates(hidden).chunk`、`hidden_gates`、`memory_gates(memory).chunk`、`memory_gates`、`cell_output`、`memory_output`、`fusion`。`src/onescience/modules/rnn/spatiotemporal_lstm.py:79`
- `TrajGRUCell.forward` 调用的对象成员包括 `flow_generator`、`input_gates(x).chunk`、`input_gates`、`recurrent_gates`。`src/onescience/modules/rnn/trajgru.py:87`
- `TrajGRU.forward` 调用的对象成员包括 `cell`。`src/onescience/modules/rnn/trajgru.py:139`

# input_schema

按时间组织的空间输入和按实现初始化的循环状态。

- `ConvLSTMCell.forward` 的形参包括 `x`、`state`。`src/onescience/modules/rnn/convlstm.py:42`
- `ConvLSTM.forward` 的形参包括 `x`、`state`。`src/onescience/modules/rnn/convlstm.py:111`
- `MCLSTMCell.forward` 的形参包括 `mass`、`auxiliary`、`storage`。`src/onescience/modules/rnn/mclstm.py:44`
- `MIMBlock.forward` 的形参包括 `x`、`previous_x`、`state`、`memory`。`src/onescience/modules/rnn/mim.py:159`
- `SpatioTemporalLSTMCell.forward` 的形参包括 `x`、`state`、`memory`。`src/onescience/modules/rnn/spatiotemporal_lstm.py:79`
- `TrajGRUCell.forward` 的形参包括 `x`、`state`。`src/onescience/modules/rnn/trajgru.py:87`
- `TrajGRU.forward` 的形参包括 `x`、`state`。`src/onescience/modules/rnn/trajgru.py:139`
- `warp_hidden` 的形参包括 `hidden`、`flow`。`src/onescience/modules/rnn/trajgru.py:15`

# output_schema

时序预测特征或下一个隐状态。

- `ConvLSTMCell.forward` 的源码返回分支包括 元组 `(next_hidden, next_cell)`。`src/onescience/modules/rnn/convlstm.py:42`
- `ConvLSTM.forward` 的源码返回分支包括 元组 `(output, tuple(states))`。`src/onescience/modules/rnn/convlstm.py:111`
- `MCLSTMCell.forward` 的源码返回分支包括 元组 `(released, next_storage)`。`src/onescience/modules/rnn/mclstm.py:44`
- `MIMBlock.forward` 的源码返回分支包括 元组 `(next_hidden, next_cell, next_memory, next_nonstationary, next_stationary)`。`src/onescience/modules/rnn/mim.py:159`
- `OneRNN.forward` 的源码返回分支包括 `self.rnn(*args, **kwargs)`。`src/onescience/modules/rnn/onernn.py:21`
- `SpatioTemporalLSTMCell.forward` 的源码返回分支包括 元组 `(next_hidden, next_cell, next_memory)`。`src/onescience/modules/rnn/spatiotemporal_lstm.py:79`
- `TrajGRUCell.forward` 的源码返回分支包括 `(1 - update) * candidate + update * state`。`src/onescience/modules/rnn/trajgru.py:87`
- `TrajGRU.forward` 的源码返回分支包括 元组 `(output if self.batch_first else output.transpose(0, 1), state)`。`src/onescience/modules/rnn/trajgru.py:139`
- `warp_hidden` 的源码返回分支包括 `F.grid_sample(hidden, grid, mode='bilinear', padding_mode='zeros', align_corners=True)`。`src/onescience/modules/rnn/trajgru.py:15`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `ConvLSTMCell` 的构造或函数参数包括 `input_channels`、`hidden_channels`、`kernel_size=3`、`bias=True`、`peephole=False`。`src/onescience/modules/rnn/convlstm.py:14`
- `ConvLSTM` 的构造或函数参数包括 `input_channels`、`hidden_channels`、`kernel_size=3`、`bias=True`、`batch_first=True`、`peephole=False`。`src/onescience/modules/rnn/convlstm.py:68`
- `MCLSTMCell` 的构造或函数参数包括 `auxiliary_features`、`cells`。`src/onescience/modules/rnn/mclstm.py:15`
- `MIMBlock` 的构造或函数参数包括 `input_channels`、`hidden_channels`、`kernel_size=3`、`bias=True`。`src/onescience/modules/rnn/mim.py:81`
- `OneRNN` 的构造或函数参数包括 `style`。`src/onescience/modules/rnn/onernn.py:14`
- `SpatioTemporalLSTMCell` 的构造或函数参数包括 `input_channels`、`hidden_channels`、`kernel_size=3`、`bias=True`。`src/onescience/modules/rnn/spatiotemporal_lstm.py:9`
- `TrajGRUCell` 的构造或函数参数包括 `input_channels`、`hidden_channels`、`links=5`。`src/onescience/modules/rnn/trajgru.py:47`
- `TrajGRU` 的构造或函数参数包括 `input_channels`、`hidden_channels`、`links=5`、`batch_first=True`。`src/onescience/modules/rnn/trajgru.py:120`
- `warp_hidden` 的构造或函数参数包括 `hidden`、`flow`。`src/onescience/modules/rnn/trajgru.py:15`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

核对时间轴、隐状态初始化及递推顺序。

- `ConvLSTMCell` 构造阶段条件 `kernel_size % 2 == 0` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:14`
- `ConvLSTMCell.forward` 条件 `x.ndim != 4 or x.shape[1] != self.input_channels` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:42`
- `ConvLSTMCell.forward` 条件 `len(state) != 2` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:42`
- `ConvLSTMCell.forward` 条件 `value.shape != shape or value.device != x.device or value.dtype != x.dtype` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:42`
- `ConvLSTM` 构造阶段条件 `not widths` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:68`
- `ConvLSTM.forward` 条件 `x.ndim != 5` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:111`
- `ConvLSTM.forward` 条件 `sequence.shape[1] == 0` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:111`
- `ConvLSTM.forward` 条件 `sequence.shape[2] != self.input_channels` 成立时抛出 `ValueError`。`src/onescience/modules/rnn/convlstm.py:111`

不同循环单元的状态 tuple 与字段不能共用。时间维和通道维取决于具体模块。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.recurrent-field-components`。

- `src/onescience/modules/rnn/convlstm.py`
- `src/onescience/modules/rnn/mclstm.py`
- `src/onescience/modules/rnn/mim.py`
- `src/onescience/modules/rnn/onernn.py`
- `src/onescience/modules/rnn/spatiotemporal_lstm.py`
- `src/onescience/modules/rnn/trajgru.py`

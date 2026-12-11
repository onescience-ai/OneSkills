# launch

各循环块由预报器的状态管理逻辑驱动。先定下输入时间轴、卷积空间轴和隐状态初值，再递推多个时效。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.rnn.convlstm import ConvLSTMCell
from onescience.modules.rnn.mclstm import MCLSTMCell
from onescience.modules.rnn.trajgru import TrajGRUCell

print("onescience.modules.rnn.convlstm.ConvLSTMCell", inspect.signature(ConvLSTMCell))
print("onescience.modules.rnn.convlstm.ConvLSTMCell.forward", inspect.signature(ConvLSTMCell.forward))
print("onescience.modules.rnn.mclstm.MCLSTMCell", inspect.signature(MCLSTMCell))
print("onescience.modules.rnn.mclstm.MCLSTMCell.forward", inspect.signature(MCLSTMCell.forward))
print("onescience.modules.rnn.trajgru.TrajGRUCell", inspect.signature(TrajGRUCell))
print("onescience.modules.rnn.trajgru.TrajGRUCell.forward", inspect.signature(TrajGRUCell.forward))
PY
```

# input_schema

ConvLSTMCell、MCLSTMCell、TrajGRUCell 的当前栅格输入和隐藏状态按各自构造宽度给定；序列由上层沿约定时间轴推进。

# runtime_interfaces

单元前向返回更新后的隐状态或状态 tuple。封装 ConvLSTM 等序列入口按模型配置组织各时刻结果。

- `modules.rnn.convlstm.ConvLSTMCell` 的调用边界为 `forward(self, x: Tensor, state=None)`。`src/onescience/modules/rnn/convlstm.py:14`
- `modules.rnn.mclstm.MCLSTMCell` 的调用边界为 `forward(self, mass: Tensor, auxiliary: Tensor, storage: Tensor | None=None)`。`src/onescience/modules/rnn/mclstm.py:15`
- `modules.rnn.trajgru.TrajGRUCell` 的调用边界为 `forward(self, x: Tensor, state: Tensor | None=None)`。`src/onescience/modules/rnn/trajgru.py:47`

# main_functions

卷积门控更新空间状态，TrajGRU 的轨迹偏移用于相邻时刻状态重采样。

# execution_resources

依赖 PyTorch。单步验证可用小场，长历史和反传会保留更多门控与状态张量。

# operation_limits

每种状态元组字段不同，改变 batch 或空间分辨率时重新初始化。独立样本不能错误共享状态。

# launch

AIFS 包装 Anemoi 的图模型。执行前需准备模型配置、图网格及与权重配套的变量顺序。四维输入和带成员轴的五维输入共用 forward。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.aifs.aifs import AIFS

print("onescience.models.aifs.aifs.AIFS", inspect.signature(AIFS))
print("onescience.models.aifs.aifs.AIFS.forward", inspect.signature(AIFS.forward))
PY
```

先用帮助核对网格、数据和权重参数，再用与检查点匹配的输入运行。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/AIFS_Single_v1
python inference.py --help
```

# input_schema

x 为归一化的 (B,T,G,V_in) 或 (B,T,E,G,V_in)。G 对应 Anemoi 网格点索引，V_in 采用模型 input_vars 的顺序。

- rank 为 4 时自动插入 E 轴。rank 为 5 时保留多成员输入。输出只在 E 等于 1 时压轴；后处理不能用固定下标把 G 误读成 E。

# runtime_interfaces

forward 转交给 Anemoi 内部模型。成员轴长度等于 1 时返回 (B,G,V_out)，多成员返回 (B,E,G,V_out)。predict 返回浮点预测。

- `models.aifs.aifs.AIFS` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/aifs/aifs.py:110`

# main_functions

读取 input_vars/output_vars 和变量索引方法来建立输入输出映射。forward 补充缺省的集合轴并按实际成员数恢复输出布局。

# execution_resources

需要相应的 Anemoi 运行环境、网格或图文件、检查点及归一化数据。图规模和历史帧数决定每批内存占用。

# operation_limits

即使 V_in 和 V_out 数量相同也应分别按对应变量表读取。统一批量后处理时先规范化 E=1 与 E>1 的返回 rank。

- 做单步一致性测试时固定同一状态，分别检查 T、G 和变量索引。检查点与网格绑定时不能只按格点总数来判断兼容。

# launch

Stormer 的 forward 消费 x、按通道排列的 variables 和 time_interval。完整推理先按同一变量顺序准备归一化数据与检查点。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.stormer.stormer import Stormer

print("onescience.models.stormer.stormer.Stormer", inspect.signature(Stormer))
print("onescience.models.stormer.stormer.Stormer.forward", inspect.signature(Stormer.forward))
PY
```

先按照同目录 README 配置天气样本、变量顺序及检查点，再运行推理脚本。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/stormer
python inference.py
```

# input_schema

x 的通道顺序由 variables 逐项指定。time_interval 与每个样本的预报间隔配套；输入场须满足 patch 与配置网格。

# runtime_interfaces

Stormer.forward(x, variables, time_interval, use_checkpoint=False) 返回网格场。示例脚本负责权重、归一化和步骤安排。

- `models.stormer.stormer.Stormer` 的调用边界为 `forward(self, x, variables, time_interval, use_checkpoint=False)`。`src/onescience/models/stormer/stormer.py:44`

# main_functions

天气变量嵌入把不同变量映射到 patch token。时效条件调节主干，输出头再还原到通道优先场。

# execution_resources

需要 PyTorch 与配套天气数据、检查点和统计量。网格 token 数、各时效批量及递推长度影响资源。

# operation_limits

改变变量列表时核对输入通道和恢复头。保留单位和真实时效，对闭环和单步结果分别评价。

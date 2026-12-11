# launch

OceanCast 用规则海洋场张量启动，输入来自统一的变量和层次列表。源脚本消费归一化参数、检查点和海陆掩码。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.oceancast.oceancast import OceanCast

print("onescience.models.oceancast.oceancast.OceanCast", inspect.signature(OceanCast))
print("onescience.models.oceancast.oceancast.OceanCast.forward", inspect.signature(OceanCast.forward))
PY
```

先按同目录 README 准备检查点、测试数据和归一化统计，再运行海洋预报。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/oceancast
python inference.py
```

# input_schema

x 按构造的 img_size、patch_size 和输入变量通道排列。经纬度、海洋层及海陆有效位置来自配套数据。

# runtime_interfaces

OceanCast.forward 返回恢复后的 (B,C_out,H,W) 海洋场。示例 inference.py 加载归一化统计、模型和待预测数据。

- `models.oceancast.oceancast.OceanCast` 的调用边界为 `forward(self, x)`。`src/onescience/models/oceancast/oceancast.py:13`

# main_functions

Patch embedding 及位置表组织规则空间 token，头将 patch 恢复成网格通道。

# execution_resources

需要 PyTorch 和 patch/位置依赖。完整推理需模型配置、权重、测试数据及归一化统计，实际开销取决于网格和预报步数。

# operation_limits

改变输入网格会影响位置嵌入和 patch token 数。评价使用一致的有效海域掩码，不能用无效格点误差代表模型表现。

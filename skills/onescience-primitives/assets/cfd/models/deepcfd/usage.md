# launch

推理入口消费带几何或边界条件的二维网格张量。切换 AutoEncoder、UNet 和 Ex 变体前，确认输入通道定义、输出头和对应权重。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.deepcfd.AutoEncoder import AutoEncoder
from onescience.models.deepcfd.UNet import UNet
from onescience.models.deepcfd.UNetEx import UNetEx

print("onescience.models.deepcfd.AutoEncoder.AutoEncoder", inspect.signature(AutoEncoder))
print("onescience.models.deepcfd.AutoEncoder.AutoEncoder.forward", inspect.signature(AutoEncoder.forward))
print("onescience.models.deepcfd.UNet.UNet", inspect.signature(UNet))
print("onescience.models.deepcfd.UNet.UNet.forward", inspect.signature(UNet.forward))
print("onescience.models.deepcfd.UNetEx.UNetEx", inspect.signature(UNetEx))
print("onescience.models.deepcfd.UNetEx.UNetEx.forward", inspect.signature(UNetEx.forward))
PY
```

先按同目录 README 配置所选网络及其权重、测试几何和样本路径。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/cfd/DeepCFD
python inference.py
```

# input_schema

二维输入一般按 (B,C,H,W) 排列。C 代表示例定义的几何和条件通道，对齐障碍物及目标流场位置。

# runtime_interfaces

选 AutoEncoder、UNet 或带多解码路径的 Ex 变体，用各自的 checkpoint。forward 将几何条件映射到规则网格物理场。

- `models.deepcfd.AutoEncoder.AutoEncoder` 的调用边界为 `forward(self, x)`。`src/onescience/models/deepcfd/AutoEncoder.py:22`
- `models.deepcfd.UNet.UNet` 的调用边界为 `forward(self, x)`。`src/onescience/models/deepcfd/UNet.py:7`
- `models.deepcfd.UNetEx.UNetEx` 的调用边界为 `forward(self, x)`。`src/onescience/models/deepcfd/UNetEx.py:43`

# main_functions

编码器降采样，解码器恢复目标网格，U-Net 变体在恢复时读取对应尺度的跳连。

# execution_resources

依赖 PyTorch。数据需使用 DeepCFD 对应预处理和几何编码，评估脚本准备模型权重、测试几何及目标场。

# operation_limits

池化和恢复造成的空间尺寸偏差应逐级检查。几何掩码与输出通道须按训练约定解释，边界误差与域内误差分别统计。

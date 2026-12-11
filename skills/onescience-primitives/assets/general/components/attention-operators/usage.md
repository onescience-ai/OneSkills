# launch

先根据输入区分卷积通道重标定、时空 cuboid、地球窗口或序列注意力。调用前由上层模型完成窗口化和掩码生成；可选融合内核按设备和依赖选择。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.attention.cbam import CBAM
from onescience.modules.attention.cuboid_attention import CuboidAttention
from onescience.modules.attention.earthattention3d import EarthAttention3D
from onescience.modules.attention.flashattention import FlashAttention

print("onescience.modules.attention.cbam.CBAM", inspect.signature(CBAM))
print("onescience.modules.attention.cbam.CBAM.forward", inspect.signature(CBAM.forward))
print("onescience.modules.attention.cuboid_attention.CuboidAttention", inspect.signature(CuboidAttention))
print("onescience.modules.attention.cuboid_attention.CuboidAttention.forward", inspect.signature(CuboidAttention.forward))
print("onescience.modules.attention.earthattention3d.EarthAttention3D", inspect.signature(EarthAttention3D))
print("onescience.modules.attention.earthattention3d.EarthAttention3D.forward", inspect.signature(EarthAttention3D.forward))
print("onescience.modules.attention.flashattention.FlashAttention", inspect.signature(FlashAttention))
print("onescience.modules.attention.flashattention.FlashAttention.forward", inspect.signature(FlashAttention.forward))
PY
```

下例检查 CBAM 的 NCHW 输入输出。该层的输出由上层决定是否接入残差。

```python
import torch
from onescience.modules.attention.cbam import CBAM

x = torch.randn(2, 8, 16, 16)
assert CBAM(channels=8)(x).shape == x.shape
```

# input_schema

CBAM 用 (B,C,H,W)，CuboidAttention 用 (B,T,H,W,C) 及可选 valid_mask。EarthAttention 使用对应二维或三维窗口 token；FlashAttention 输入按版本的 Q/K/V 或 x 契约准备。

# runtime_interfaces

CBAM.forward 返回同形特征。CuboidAttention 包含切窗和恢复，EarthAttention 的窗口分组由前后层配合。不能假定所有注意力接口返回权重。

- `modules.attention.cbam.CBAM` 的调用边界为 `forward(self, x: Tensor)`。`src/onescience/modules/attention/cbam.py:61`
- `modules.attention.cuboid_attention.CuboidAttention` 的调用边界为 `forward(self, x, valid_mask=None)`。`src/onescience/modules/attention/cuboid_attention.py:40`
- `modules.attention.earthattention3d.EarthAttention3D` 的调用边界为 `forward(self, x: torch.Tensor, mask=None)`。`src/onescience/modules/attention/earthattention3d.py:10`
- `modules.attention.flashattention.FlashAttention` 的调用边界为 `forward(self, x, mask=None)`。`src/onescience/modules/attention/flashattention.py:7`

# main_functions

CBAM 先作通道门控再作空间门控；cuboid 路线各块内部计算注意力；EarthAttention 加入位置偏置；线性和 Nyström 实现改变 token 交互方式。

# execution_resources

纯 PyTorch 实现可在 CPU 检查形状。融合注意力依赖适配的设备和构建；窗口长度、头、batch 决定注意力存储。

# operation_limits

掩码广播要按实际 query/key 或有效格点定义。更换实现前对比窗口切分、恢复后的 token 顺序以及是否返回权重。

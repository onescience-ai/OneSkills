# launch

卷积块消费通道优先特征。地理填充需指定对应空间轴，PartialConv2d 还要按其接口传入有效位置掩码。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.block.convnext import ConvNeXtBlock2d
from onescience.modules.block.depthwise_separable_conv import DepthwiseSeparableConv2d
from onescience.modules.block.geographic_padding import GeographicPadding2d
from onescience.modules.block.partial_conv import PartialConv2d

print("onescience.modules.block.convnext.ConvNeXtBlock2d", inspect.signature(ConvNeXtBlock2d))
print("onescience.modules.block.convnext.ConvNeXtBlock2d.forward", inspect.signature(ConvNeXtBlock2d.forward))
print("onescience.modules.block.depthwise_separable_conv.DepthwiseSeparableConv2d", inspect.signature(DepthwiseSeparableConv2d))
print("onescience.modules.block.geographic_padding.GeographicPadding2d", inspect.signature(GeographicPadding2d))
print("onescience.modules.block.geographic_padding.GeographicPadding2d.forward", inspect.signature(GeographicPadding2d.forward))
print("onescience.modules.block.partial_conv.PartialConv2d", inspect.signature(PartialConv2d))
print("onescience.modules.block.partial_conv.PartialConv2d.forward", inspect.signature(PartialConv2d.forward))
PY
```

用默认卷积核、padding 和步长检查二维深度可分离卷积的通道投影。

```python
import torch
from onescience.modules.block.depthwise_separable_conv import DepthwiseSeparableConv2d

layer = DepthwiseSeparableConv2d(in_channels=4, out_channels=6)
assert layer(torch.randn(2, 4, 9, 11)).shape == (2, 6, 9, 11)
```

# input_schema

卷积块接收通道优先二维或三维场。地理 padding 前确认周期轴及是否包含极点；PartialConv2d 的 mask 与空间尺寸匹配。

# runtime_interfaces

DepthwiseSeparableConv2d 投影到 out_channels，默认 kernel_size=3、stride=1、padding=1 保持 H、W。ConvNeXtBlock2d 和部分卷积各自按父模型接口返回更新后的特征。

- `modules.block.convnext.ConvNeXtBlock2d` 的调用边界为 `forward(self, x)`。`src/onescience/modules/block/convnext.py:14`
- `modules.block.depthwise_separable_conv.DepthwiseSeparableConv2d` 的调用边界为 `__init__(self, in_channels, out_channels, kernel_size=3, stride=1, padding=1, dilation=1, bias=False, depth_multiplier=1)`。`src/onescience/modules/block/depthwise_separable_conv.py:40`
- `modules.block.geographic_padding.GeographicPadding2d` 的调用边界为 `forward(self, x: Tensor)`。`src/onescience/modules/block/geographic_padding.py:14`
- `modules.block.partial_conv.PartialConv2d` 的调用边界为 `forward(self, x: Tensor, mask: Tensor)`。`src/onescience/modules/block/partial_conv.py:18`

# main_functions

深度可分离卷积先逐输入通道卷积再做点卷积。地理填充补齐边界；部分卷积由有效值参与计算。

# execution_resources

需要 PyTorch。小图可在 CPU 单独试验 padding、stride、mask；较大体数据的时间和内存随空间维度增长。

# operation_limits

改变卷积核后显式重新选择 padding。缺测位置 mask 不等同于物理值为零；沿周期轴的补齐规则要匹配上游网格。

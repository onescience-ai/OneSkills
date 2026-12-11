# component_info

常用卷积块、边界填充和空间特征处理。

实现入口包括 `ConvNeXtBlock2d`, `GeographicPadding2d`, `PartialConv2d`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先确认空间轴、通道和边界类型，再用包含边缘和缺测区的输入检查填充及有效区传播。

- `ConvNeXtBlock2d.forward` 调用的对象成员包括 `depthwise(x).permute`、`depthwise`、`mlp`、`norm`、`drop_path`。`src/onescience/modules/block/convnext.py:44`
- `PartialConv2d.forward` 调用的对象成员包括 `conv`。`src/onescience/modules/block/partial_conv.py:59`

# input_schema

卷积特征图以及可选有效区掩码或地理周期边界。

- `ConvNeXtBlock2d.forward` 的形参包括 `x`。`src/onescience/modules/block/convnext.py:44`
- `GeographicPadding2d.forward` 的形参包括 `x`。`src/onescience/modules/block/geographic_padding.py:38`
- `PartialConv2d.forward` 的形参包括 `x`、`mask`。`src/onescience/modules/block/partial_conv.py:59`

# output_schema

变换后的特征图。带掩码分支还需按源码读取掩码结果。

- `ConvNeXtBlock2d.forward` 的源码返回分支包括 `x + residual.reshape_as(features)`。`src/onescience/modules/block/convnext.py:44`
- `GeographicPadding2d.forward` 的源码返回分支包括 `extended`。`src/onescience/modules/block/geographic_padding.py:38`
- `PartialConv2d.forward` 的源码返回分支包括 元组 `(torch.where(updated, output, torch.zeros_like(output)), updated)`。`src/onescience/modules/block/partial_conv.py:59`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `ConvNeXtBlock2d` 的构造或函数参数包括 `channels`、`kernel_size=7`、`layer_scale_init=1e-06`、`expansion=4`、`drop_path=0.0`。`src/onescience/modules/block/convnext.py:14`
- `DepthwiseSeparableConv2d` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=3`、`stride=1`、`depth_multiplier=1`、`padding=1`、`dilation=1`、`bias=False`。`src/onescience/modules/block/depthwise_separable_conv.py:40`
- `DepthwiseSeparableConv3d` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=3`、`stride=1`、`depth_multiplier=1`、`padding=1`、`dilation=1`、`bias=False`。`src/onescience/modules/block/depthwise_separable_conv.py:58`
- `GeographicPadding2d` 的构造或函数参数包括 `latitude_pad=1`、`longitude_pad=0`。`src/onescience/modules/block/geographic_padding.py:14`
- `PartialConv2d` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=3`、`stride=1`、`padding=1`、`dilation=1`、`bias=True`。`src/onescience/modules/block/partial_conv.py:18`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

卷积前核对通道与 mask，遇到地理边界时按实际周期轴选择填充。

- `ConvNeXtBlock2d` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:14`
- `ConvNeXtBlock2d` 构造阶段条件 `kernel_size % 2 == 0` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:14`
- `ConvNeXtBlock2d` 构造阶段条件 `not math.isfinite(layer_scale_init) or not 0 <= drop_path <= 1` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:14`
- `ConvNeXtBlock2d.forward` 条件 `x.ndim != 4 or x.shape[1] != self.channels or min(x.shape) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:44`
- `GeographicPadding2d` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 0` 成立时抛出 `ValueError`。`src/onescience/modules/block/geographic_padding.py:14`
- `GeographicPadding2d` 构造阶段条件 `latitude_pad == 0` 成立时抛出 `ValueError`。`src/onescience/modules/block/geographic_padding.py:14`
- `GeographicPadding2d.forward` 条件 `x.ndim != 4 or x.shape[0] < 1 or x.shape[1] < 1` 成立时抛出 `ValueError`。`src/onescience/modules/block/geographic_padding.py:38`
- `GeographicPadding2d.forward` 条件 `height <= self.latitude_pad or width < 2 or width % 2` 成立时抛出 `ValueError`。`src/onescience/modules/block/geographic_padding.py:38`

缺测 mask 和零值物理场需要分别处理。边界编码随纬度、经度和周期轴变化。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.network-blocks`。

- `src/onescience/modules/block/convnext.py`
- `src/onescience/modules/block/depthwise_separable_conv.py`
- `src/onescience/modules/block/geographic_padding.py`
- `src/onescience/modules/block/partial_conv.py`

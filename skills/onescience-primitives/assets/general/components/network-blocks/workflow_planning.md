# description

常用卷积块、边界填充和空间特征处理。

# when_to_use

选择深度可分离卷积、ConvNeXt、地理填充或 PartialConv 前，先确定通道布局与缺测区域语义。

# inputs

卷积特征图以及可选有效区掩码或地理周期边界。

`ConvNeXtBlock2d.forward` 的形参包括 `x`。`src/onescience/modules/block/convnext.py:44`

# outputs

变换后的特征图。带掩码分支还需按源码读取掩码结果。

`ConvNeXtBlock2d.forward` 的源码返回分支包括 `x + residual.reshape_as(features)`。`src/onescience/modules/block/convnext.py:44`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 先确认空间轴、通道和边界类型，再用包含边缘和缺测区的输入检查填充及有效区传播。
3. 用含边界及无效值的小图检查 masked 路线，另用周期一致的场核对地理填充。

# constraints

卷积前核对通道与 mask，遇到地理边界时按实际周期轴选择填充。

- `ConvNeXtBlock2d` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:14`
- `ConvNeXtBlock2d` 构造阶段条件 `kernel_size % 2 == 0` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:14`
- `ConvNeXtBlock2d` 构造阶段条件 `not math.isfinite(layer_scale_init) or not 0 <= drop_path <= 1` 成立时抛出 `ValueError`。`src/onescience/modules/block/convnext.py:14`

# next_phase_recommendation

缺测 mask 和零值物理场需要分别处理。边界编码随纬度、经度和周期轴变化。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`ConvNeXtBlock2d.forward` 的形参包括 `x`。`src/onescience/modules/block/convnext.py:44`

# architecture_overview

独立的三维 U-Net 使用编码器、解码器和跳连输出体网格场。

`UNet` 的成员中，`encoder` 对应 `EncoderBlock`、`decoder` 对应 `DecoderBlock`。`src/onescience/models/unet/unet.py:405`

# parameter_scale

编码器通道计划和池化层级控制瓶颈尺寸和显存开销。

- `UNet` 的构造或函数参数包括 `in_channels`、`out_channels`、`model_depth=5`、`feature_map_channels=[64, 64, 128, 128, 256, 256, 512, 512, 1024, 1024]`、`conv_activation='relu'`、`conv_transpose_activation=None`、`pooling_type='MaxPool3d'`、`pool_size=2`、`num_conv_blocks=2`。`src/onescience/models/unet/unet.py:405`

# architecture_structure

编码器逐级卷积及池化，解码器通过上采样和与编码器的跳连恢复体数据。

- `UNet` 的构造成员包括 `encoder`（`EncoderBlock`）、`decoder`（`DecoderBlock`）。`src/onescience/models/unet/unet.py:405`

# input_schema

形状 (B,C,D,H,W) 的体网格，通道由 in_channels 配置决定。

- `UNet.forward` 的形参包括 `x`。`src/onescience/models/unet/unet.py:476`

# output_schema

体网格预测，输出通道及尺寸由构造和解码配置决定。

- `UNet.forward` 的源码返回分支包括 `x`。`src/onescience/models/unet/unet.py:476`

# shape_transformations

输入 (B,C,D,H,W) 逐层缩小空间轴。上采样后核对跳连的三个空间尺寸。

- `UNet.forward` 中 `x` 取 `torch.cat([x, skip_features[concats]], dim=1)`。`src/onescience/models/unet/unet.py:476`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.module`。

# common_modification_points

变更池化级数或反卷积时先逐级计算输出尺寸，再检查尺度与跳连。

先用最小体场验证池化尺度与跳连形状，再用目标体网格检查通道语义。

# implementation_risks

输入采用五维体数据布局。池化和上采样前核对各维长度及 skip shape。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.models.unet-3d`。

- `src/onescience/models/unet/unet.py`

# description

独立的三维 U-Net 使用编码器、解码器和跳连输出体网格场。

# when_to_use

规则体网格需要多尺度预测时使用。深度、高度和宽度须满足相应池化及恢复路径。

# inputs

形状 (B,C,D,H,W) 的体网格，通道由 in_channels 配置决定。

`UNet.forward` 的形参包括 `x`。`src/onescience/models/unet/unet.py:476`

# outputs

体网格预测，输出通道及尺寸由构造和解码配置决定。

`UNet.forward` 的源码返回分支包括 `x`。`src/onescience/models/unet/unet.py:476`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 先用最小体场验证池化尺度与跳连形状，再用目标体网格检查通道语义。
3. 用最小通道优先体张量逐级检查跳连相容，输出检查目标通道及三个空间轴。

# constraints

输入采用五维体数据布局。池化和上采样前核对各维长度及 skip shape。

# next_phase_recommendation

变更池化级数或反卷积时先逐级计算输出尺寸，再检查尺度与跳连。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`UNet.forward` 的形参包括 `x`。`src/onescience/models/unet/unet.py:476`

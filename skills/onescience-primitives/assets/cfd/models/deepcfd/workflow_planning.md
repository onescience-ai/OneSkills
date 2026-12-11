# description

使用卷积自编码器或 U-Net 将规则网格上的几何和条件特征映射为流场。Ex 变体提供额外的解码路径。

# when_to_use

有固定规则栅格及几何编码时比较自编码器或 U-Net。比较带跳连和 Ex 变体时保持数据布局一致。

# inputs

包含几何和物理条件通道的规则二维网格。

`AutoEncoder.forward` 的形参包括 `x`。`src/onescience/models/deepcfd/AutoEncoder.py:41`

# outputs

U-Net 或自编码器解码后输出流场，使用通道定义解释物理量。

`AutoEncoder.forward` 的源码返回分支包括 `self.decoder(self.encoder(x))`。`src/onescience/models/deepcfd/AutoEncoder.py:41`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 用同一网格和掩码比较 AutoEncoder、UNet 与 Ex 变体，单独查看障碍物边界附近误差。
3. 验证卷积输入为通道优先，核对障碍物掩码。将内部、边界及不同流场量的误差分别统计。

# constraints

网格特征遵循 PyTorch 卷积布局。边界附近误差与全网格平均误差宜分别统计。

- `AutoEncoder` 构造阶段断言 `len(filters) > 0`。`src/onescience/models/deepcfd/AutoEncoder.py:22`
- `AutoEncoderEx` 构造阶段断言 `len(filters) > 0`。`src/onescience/models/deepcfd/AutoEncoderEx.py:8`

# next_phase_recommendation

修改编码层通道或输入大小时测量上下采样各级尺寸，再校对 Ex 分支的输出物理量。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`AutoEncoder.forward` 的形参包括 `x`。`src/onescience/models/deepcfd/AutoEncoder.py:41`

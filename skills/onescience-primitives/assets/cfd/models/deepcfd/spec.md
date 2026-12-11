# architecture_overview

使用卷积自编码器或 U-Net 将规则网格上的几何和条件特征映射为流场。Ex 变体提供额外的解码路径。

`AutoEncoder` 的成员中，`encoder` 对应 `nn.Sequential`、`decoder` 对应 `nn.Sequential`。`src/onescience/models/deepcfd/AutoEncoder.py:22`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `AutoEncoder` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=3`、`weight_norm=True`、`batch_norm=True`、`activation=nn.ReLU`、`final_activation=None`、`filters=[8, 16, 32, 64]`。`src/onescience/models/deepcfd/AutoEncoder.py:22`
- `AutoEncoderEx` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=3`、`weight_norm=True`、`batch_norm=True`、`activation=nn.ReLU`、`final_activation=None`、`filters=[8, 16, 16, 32]`。`src/onescience/models/deepcfd/AutoEncoderEx.py:8`
- `UNet` 的构造或函数参数包括 `in_channels`、`out_channels`、`base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/models/deepcfd/UNet.py:7`
- `UNetEx` 的构造或函数参数包括 `in_channels`、`out_channels`、`base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/models/deepcfd/UNetEx.py:43`

# architecture_structure

二维卷积编码器提取几何条件下的局部及多尺度特征，解码器恢复流场。

- `AutoEncoder` 的构造成员包括 `encoder`（`nn.Sequential`）、`decoder`（`nn.Sequential`）。`src/onescience/models/deepcfd/AutoEncoder.py:22`
- `AutoEncoderEx` 的构造成员包括 `encoder`（`nn.Sequential`）、`decoder`（`nn.Sequential`）。`src/onescience/models/deepcfd/AutoEncoderEx.py:8`
- `UNet` 的构造成员包括 `encoder`（`UNetEncoder2D`）、`decoder`（`UNetDecoder2D`）、`head`（`UNetHead2D`）。`src/onescience/models/deepcfd/UNet.py:7`
- `UNetEx` 的构造成员包括 `encoder`（`UNetEncoder2D`）、`decoders`（`nn.ModuleList`）。`src/onescience/models/deepcfd/UNetEx.py:43`

# input_schema

包含几何和物理条件通道的规则二维网格。

- `AutoEncoder.forward` 的形参包括 `x`。`src/onescience/models/deepcfd/AutoEncoder.py:41`
- `AutoEncoderEx.forward` 的形参包括 `x`。`src/onescience/models/deepcfd/AutoEncoderEx.py:30`
- `UNet.forward` 的形参包括 `x`。`src/onescience/models/deepcfd/UNet.py:69`
- `UNetEx.forward` 的形参包括 `x`。`src/onescience/models/deepcfd/UNetEx.py:98`

# output_schema

U-Net 或自编码器解码后输出流场，使用通道定义解释物理量。

- `AutoEncoder.forward` 的源码返回分支包括 `self.decoder(self.encoder(x))`。`src/onescience/models/deepcfd/AutoEncoder.py:41`
- `AutoEncoderEx.forward` 的源码返回分支包括 `torch.cat(y, dim=1)`。`src/onescience/models/deepcfd/AutoEncoderEx.py:30`
- `UNet.forward` 的源码返回分支包括 `logits`。`src/onescience/models/deepcfd/UNet.py:69`
- `UNetEx.forward` 的源码返回分支包括 `torch.cat(outputs, dim=1)`。`src/onescience/models/deepcfd/UNetEx.py:98`

# shape_transformations

通道优先栅格进入编码器，U-Net 变体在解码时用匹配的跳连恢复空间表示。

- `AutoEncoderEx.forward` 中返回 `torch.cat(y, dim=1)`。`src/onescience/models/deepcfd/AutoEncoderEx.py:30`
- `UNetEx.forward` 中返回 `torch.cat(outputs, dim=1)`。`src/onescience/models/deepcfd/UNetEx.py:98`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.models.deepcfd`、`onescience.modules.decoder`、`onescience.modules.encoder`、`onescience.modules.head`。

# common_modification_points

修改编码层通道或输入大小时测量上下采样各级尺寸，再校对 Ex 分支的输出物理量。

- `AutoEncoder.forward` 调用的对象成员包括 `decoder`、`encoder`。`src/onescience/models/deepcfd/AutoEncoder.py:41`
- `AutoEncoderEx.forward` 调用的对象成员包括 `encoder`。`src/onescience/models/deepcfd/AutoEncoderEx.py:30`
- `UNet.forward` 调用的对象成员包括 `encoder`、`decoder`、`head`。`src/onescience/models/deepcfd/UNet.py:69`

# implementation_risks

网格特征遵循 PyTorch 卷积布局。边界附近误差与全网格平均误差宜分别统计。

- `AutoEncoder` 构造阶段断言 `len(filters) > 0`。`src/onescience/models/deepcfd/AutoEncoder.py:22`
- `AutoEncoderEx` 构造阶段断言 `len(filters) > 0`。`src/onescience/models/deepcfd/AutoEncoderEx.py:8`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.deepcfd`。

- `src/onescience/models/deepcfd/AutoEncoder.py`
- `src/onescience/models/deepcfd/AutoEncoderEx.py`
- `src/onescience/models/deepcfd/UNet.py`
- `src/onescience/models/deepcfd/UNetEx.py`

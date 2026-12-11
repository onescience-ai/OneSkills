# component_info

将网格、图、空间采样点或随机变量编码到模型表征。

实现入口包括 `GraphViTEncoder`, `UNetEncoder1D`, `UNetEncoder2D`, `UNetEncoder3D`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按目标解码器选择表征，保留跳连和位置索引，再做编码到恢复的往返检查。

- `GraphViTEncoder.forward` 调用的对象成员包括 `encoder_node`、`encoder_edge`、`encoder_gn[i]`。`src/onescience/modules/encoder/graphvit_encoder.py:64`
- `UNetEncoder1D.forward` 调用的对象成员包括 `inc`。`src/onescience/modules/encoder/unet_encoder.py:47`
- `UNetEncoder2D.forward` 调用的对象成员包括 `inc`。`src/onescience/modules/encoder/unet_encoder.py:90`
- `UNetEncoder3D.forward` 调用的对象成员包括 `inc`。`src/onescience/modules/encoder/unet_encoder.py:132`

# input_schema

规则网格、图节点及边、坐标或随机编码的条件字段。

- `GraphViTEncoder.forward` 的形参包括 `mesh_pos`、`edges`、`states`、`node_type`、`pos_enc`。`src/onescience/modules/encoder/graphvit_encoder.py:64`
- `UNetEncoder1D.forward` 的形参包括 `x`。`src/onescience/modules/encoder/unet_encoder.py:47`
- `UNetEncoder2D.forward` 的形参包括 `x`。`src/onescience/modules/encoder/unet_encoder.py:90`
- `UNetEncoder3D.forward` 的形参包括 `x`。`src/onescience/modules/encoder/unet_encoder.py:132`

# output_schema

潜在网格、节点表征或潜变量分布参数。

- `GraphViTEncoder.forward` 的源码返回分支包括 元组 `(V, E)`。`src/onescience/modules/encoder/graphvit_encoder.py:64`
- `UNetEncoder1D.forward` 的源码返回分支包括 `features`。`src/onescience/modules/encoder/unet_encoder.py:47`
- `UNetEncoder2D.forward` 的源码返回分支包括 `features`。`src/onescience/modules/encoder/unet_encoder.py:90`
- `UNetEncoder3D.forward` 的源码返回分支包括 `features`。`src/onescience/modules/encoder/unet_encoder.py:132`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `GraphViTEncoder` 的构造或函数参数包括 `state_size=3`、`nb_gn=4`、`pos_length=7`。`src/onescience/modules/encoder/graphvit_encoder.py:6`
- `UNetEncoder1D` 的构造或函数参数包括 `in_channels`、`base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/modules/encoder/unet_encoder.py:9`
- `UNetEncoder2D` 的构造或函数参数包括 `in_channels`、`base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/modules/encoder/unet_encoder.py:54`
- `UNetEncoder3D` 的构造或函数参数包括 `in_channels`、`base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/modules/encoder/unet_encoder.py:97`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.layer`、`onescience.modules.mlp`。

# usage_and_risks

组织好 batch、坐标和边特征，配对使用编码器和解码器。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.encoder-components`。

- `src/onescience/modules/encoder/graphvit_encoder.py`
- `src/onescience/modules/encoder/unet_encoder.py`

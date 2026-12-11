# component_info

按网格、图或条件神经场恢复输出特征。

实现入口包括 `GraphViTDecoder`, `UNetDecoder1D`, `UNetDecoder2D`, `UNetDecoder3D`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

确定与编码器配套的索引和跳连，再校验输出布局与目标数据。

- `GraphViTDecoder.forward` 调用的对象成员包括 `gnn`、`final_mlp`。`src/onescience/modules/decoder/graphvit_decoder.py:47`

# input_schema

编码特征、跳连、坐标或边索引，随网格、图解码器变化。

- `GraphViTDecoder.forward` 的形参包括 `W`、`V`、`clusters`、`positional_encoding`、`edges`、`E`。`src/onescience/modules/decoder/graphvit_decoder.py:47`
- `UNetDecoder1D.forward` 的形参包括 `features`。`src/onescience/modules/decoder/unet_decoder.py:42`
- `UNetDecoder2D.forward` 的形参包括 `features`。`src/onescience/modules/decoder/unet_decoder.py:88`
- `UNetDecoder3D.forward` 的形参包括 `features`。`src/onescience/modules/decoder/unet_decoder.py:130`

# output_schema

恢复后的网格或节点任务表示。

- `GraphViTDecoder.forward` 的源码返回分支包括 `final_state`。`src/onescience/modules/decoder/graphvit_decoder.py:47`
- `UNetDecoder1D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/decoder/unet_decoder.py:42`
- `UNetDecoder2D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/decoder/unet_decoder.py:88`
- `UNetDecoder3D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/decoder/unet_decoder.py:130`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `GraphViTDecoder` 的构造或函数参数包括 `w_size`、`state_size`、`pos_length`。`src/onescience/modules/decoder/graphvit_decoder.py:6`
- `UNetDecoder1D` 的构造或函数参数包括 `base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/modules/decoder/unet_decoder.py:5`
- `UNetDecoder2D` 的构造或函数参数包括 `base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/modules/decoder/unet_decoder.py:50`
- `UNetDecoder3D` 的构造或函数参数包括 `base_channels=16`、`normtype='bn'`、`kernel_size=3`、`num_stages=2`、`bilinear=True`。`src/onescience/modules/decoder/unet_decoder.py:96`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.layer`、`onescience.modules.mlp`。

# usage_and_risks

恢复布局必须与对应编码器的索引、跳连、坐标或 patch 定义一致。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.decoder-components`。

- `src/onescience/modules/decoder/graphvit_decoder.py`
- `src/onescience/modules/decoder/unet_decoder.py`

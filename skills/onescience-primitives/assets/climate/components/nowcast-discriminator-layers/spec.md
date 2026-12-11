# component_info

临近预报的空间判别和谱归一化层。

实现入口包括 `LBlockDown`, `DBlock2D_1`, `DBlock3D_1`, `SpaDiscriminator`, `SpectralNorm`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

对齐真实与预测场的形状和预处理，检查判别分支与生成分支的数据契约。

- `LBlockDown.forward` 调用的对象成员包括 `conv`、`relu`。`src/onescience/modules/layer/discrimination/DBlock2.py:11`
- `DBlock2D_1.forward` 调用的对象成员包括 `conv`。`src/onescience/modules/layer/discrimination/DBlock2.py:25`
- `DBlock3D_1.forward` 调用的对象成员包括 `conv1`、`maxpool_3d`、`conv3_1`、`relu`、`conv3_2`。`src/onescience/modules/layer/discrimination/DBlock2.py:38`
- `SpaDiscriminator.forward` 调用的对象成员包括 `DBlockDown_1`、`DBlockDown_2`、`DBlockDown_3`、`DBlockDown_4`、`DBlockDown_5`、`DBlock_6`、`sum_pool`、`linear`、`relu`。`src/onescience/modules/layer/discrimination/SpaDiscriminator.py:23`
- `SpectralNorm.forward` 调用的对象成员包括 `_update_u_v`、`module.forward`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:60`

# input_schema

临近预报的空间观测或预测张量，使用一致网格布局。

- `LBlockDown.forward` 的形参包括 `x`。`src/onescience/modules/layer/discrimination/DBlock2.py:11`
- `DBlock2D_1.forward` 的形参包括 `x`。`src/onescience/modules/layer/discrimination/DBlock2.py:25`
- `DBlock3D_1.forward` 的形参包括 `x`。`src/onescience/modules/layer/discrimination/DBlock2.py:38`
- `SpaDiscriminator.forward` 的形参包括 `x`。`src/onescience/modules/layer/discrimination/SpaDiscriminator.py:23`
- `l2normalize` 的形参包括 `v`、`eps`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:5`
- `depth_to_space` 的形参包括 `tensor`、`scale_factor`。`src/onescience/modules/layer/discrimination/utils.py:4`

# output_schema

判别得分或面向判别网络的中间特征。

- `LBlockDown.forward` 的源码返回分支包括 `out`。`src/onescience/modules/layer/discrimination/DBlock2.py:11`
- `DBlock2D_1.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/discrimination/DBlock2.py:25`
- `DBlock3D_1.forward` 的源码返回分支包括 `out`。`src/onescience/modules/layer/discrimination/DBlock2.py:38`
- `SpaDiscriminator.forward` 的源码返回分支包括 `data`。`src/onescience/modules/layer/discrimination/SpaDiscriminator.py:23`
- `SpectralNorm.forward` 的源码返回分支包括 `self.module.forward(*args)`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:60`
- `l2normalize` 的源码返回分支包括 `v / (v.norm() + eps)`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:5`
- `depth_to_space` 的源码返回分支包括 `tensor`。`src/onescience/modules/layer/discrimination/utils.py:4`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `LBlockDown` 的构造或函数参数包括 `in_channels`、`out_channels`。`src/onescience/modules/layer/discrimination/DBlock2.py:5`
- `DBlock2D_1` 的构造或函数参数包括 `in_channels`、`out_channels`。`src/onescience/modules/layer/discrimination/DBlock2.py:20`
- `DBlock3D_1` 的构造或函数参数包括 `in_channels`、`out_channels`。`src/onescience/modules/layer/discrimination/DBlock2.py:29`
- `SpectralNorm` 的构造或函数参数包括 `module`、`name='weight'`、`power_iterations=1`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:9`
- `l2normalize` 的构造或函数参数包括 `v`、`eps=1e-12`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:5`
- `depth_to_space` 的构造或函数参数包括 `scale_factor`、`tensor`。`src/onescience/modules/layer/discrimination/utils.py:4`

# key_dependencies

相关源码可见外部导入 `DBlock`、`numpy`、`spectralNormalization`、`torch`、`utils`。

# usage_and_risks

按照训练预处理提供空间布局，维持真实与预测样本相同的变量组织。

- `depth_to_space` 条件 `ch % (scale_factor * scale_factor) != 0` 成立时抛出 `ValueError`。`src/onescience/modules/layer/discrimination/utils.py:4`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.nowcast-discriminator-layers`。

- `src/onescience/modules/layer/discrimination/DBlock2.py`
- `src/onescience/modules/layer/discrimination/SpaDiscriminator.py`
- `src/onescience/modules/layer/discrimination/spectralNormalization.py`
- `src/onescience/modules/layer/discrimination/utils.py`

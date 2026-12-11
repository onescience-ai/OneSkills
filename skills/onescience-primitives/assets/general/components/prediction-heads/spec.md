# component_info

将模型特征映射到场值、分布参数或任务输出。

实现入口包括 `BernoulliGammaHead`, `GaussianOutputHead`, `MaskedMSAHead`, `UNetHead1D`, `UNetHead2D`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

根据目标任务匹配头，再检查概率参数语义与有效范围。

- `BernoulliGammaHead.forward` 调用的对象成员包括 `projection(features).chunk`、`projection`。`src/onescience/modules/head/bernoulli_gamma_head.py:71`
- `GaussianOutputHead.forward` 调用的对象成员包括 `projection(features).chunk`、`projection`。`src/onescience/modules/head/gaussian_head.py:42`
- `MaskedMSAHead.forward` 调用的对象成员包括 `linear`。`src/onescience/modules/head/maskedmsahead.py:24`
- `UNetHead1D.forward` 调用的对象成员包括 `conv`。`src/onescience/modules/head/unet_head.py:31`
- `UNetHead2D.forward` 调用的对象成员包括 `conv`。`src/onescience/modules/head/unet_head.py:63`
- `UNetHead3D.forward` 调用的对象成员包括 `conv`。`src/onescience/modules/head/unet_head.py:95`

# input_schema

骨干特征，输出头构造参数决定目标宽度或分布通道。

- `BernoulliGammaHead.forward` 的形参包括 `features`。`src/onescience/modules/head/bernoulli_gamma_head.py:71`
- `GaussianOutputHead.forward` 的形参包括 `features`。`src/onescience/modules/head/gaussian_head.py:42`
- `MaskedMSAHead.forward` 的形参包括 `m`。`src/onescience/modules/head/maskedmsahead.py:24`
- `UNetHead1D.forward` 的形参包括 `x`。`src/onescience/modules/head/unet_head.py:31`
- `UNetHead2D.forward` 的形参包括 `x`。`src/onescience/modules/head/unet_head.py:63`
- `UNetHead3D.forward` 的形参包括 `x`。`src/onescience/modules/head/unet_head.py:95`

# output_schema

任务预测或概率分布参数。

- `BernoulliGammaHead.forward` 的源码返回分支包括 元组 `(wet_logits, F.softplus(raw_shape) + self.min_shape, F.softplus(raw_rate) + self.min_rate)`。`src/onescience/modules/head/bernoulli_gamma_head.py:71`
- `GaussianOutputHead.forward` 的源码返回分支包括 元组 `(mean, F.softplus(raw_scale) + self.min_scale)`。`src/onescience/modules/head/gaussian_head.py:42`
- `MaskedMSAHead.forward` 的源码返回分支包括 `logits`。`src/onescience/modules/head/maskedmsahead.py:24`
- `UNetHead1D.forward` 的源码返回分支包括 `self.conv(x)`。`src/onescience/modules/head/unet_head.py:31`
- `UNetHead2D.forward` 的源码返回分支包括 `self.conv(x)`。`src/onescience/modules/head/unet_head.py:63`
- `UNetHead3D.forward` 的源码返回分支包括 `self.conv(x)`。`src/onescience/modules/head/unet_head.py:95`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `BernoulliGammaHead` 的构造或函数参数包括 `in_channels`、`out_channels`、`spatial_dims=0`、`min_shape=0.0001`、`min_rate=0.0001`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `GaussianOutputHead` 的构造或函数参数包括 `in_channels`、`out_channels`、`spatial_dims=0`、`min_scale=0.0001`。`src/onescience/modules/head/gaussian_head.py:16`
- `MaskedMSAHead` 的构造或函数参数包括 `c_m`、`c_out`。`src/onescience/modules/head/maskedmsahead.py:4`
- `UNetHead1D` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=1`。`src/onescience/modules/head/unet_head.py:3`
- `UNetHead2D` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=1`。`src/onescience/modules/head/unet_head.py:35`
- `UNetHead3D` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size=1`。`src/onescience/modules/head/unet_head.py:67`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

从任务目标确认输出语义。概率头的参数按所用分布解释。

- `BernoulliGammaHead` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `BernoulliGammaHead` 构造阶段条件 `isinstance(spatial_dims, bool) or not isinstance(spatial_dims, int) or spatial_dims not in (0, 1, 2, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `BernoulliGammaHead` 构造阶段条件 `not math.isfinite(value) or value <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `GaussianOutputHead` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/head/gaussian_head.py:16`
- `GaussianOutputHead` 构造阶段条件 `isinstance(spatial_dims, bool) or not isinstance(spatial_dims, int) or spatial_dims not in (0, 1, 2, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/head/gaussian_head.py:16`
- `GaussianOutputHead` 构造阶段条件 `not math.isfinite(min_scale) or min_scale <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/head/gaussian_head.py:16`
- `GaussianOutputHead.forward` 条件 `features.ndim < 1 or (self.spatial_dims and features.ndim != self.spatial_dims + 2)` 成立时抛出 `ValueError`。`src/onescience/modules/head/gaussian_head.py:42`
- `GaussianOutputHead.forward` 条件 `features.shape[axis] != self.in_channels or min(features.shape) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/head/gaussian_head.py:42`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.prediction-heads`。

- `src/onescience/modules/head/bernoulli_gamma_head.py`
- `src/onescience/modules/head/gaussian_head.py`
- `src/onescience/modules/head/maskedmsahead.py`
- `src/onescience/modules/head/unet_head.py`

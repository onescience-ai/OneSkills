# component_info

FFT 分发和球面谱卷积组件。

实现入口包括 `SphericalSpectralConv2d`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

根据网格选择 FFT 或球面谱组件，验证正逆变换与保留模态。

- `SphericalSpectralConv2d.forward` 调用的对象成员包括 `sht`、`inverse_sht`。`src/onescience/modules/fft/spherical_spectral_conv.py:52`

# input_schema

规则网格或球面场，提供变换维、模式或球面谱配置。

- `SphericalSpectralConv2d.forward` 的形参包括 `x`。`src/onescience/modules/fft/spherical_spectral_conv.py:52`

# output_schema

频谱、逆变换场或经球面谱卷积的场。

- `SphericalSpectralConv2d.forward` 的源码返回分支包括 `output if self.bias is None else output + self.bias`。`src/onescience/modules/fft/spherical_spectral_conv.py:52`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `SphericalSpectralConv2d` 的构造或函数参数包括 `in_channels`、`out_channels`、`grid='equiangular'`、`nlat`、`nlon`、`lmax=None`、`mmax=None`、`bias=False`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

选择与边界、物理轴和频谱表示相符的变换。

- `SphericalSpectralConv2d` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`
- `SphericalSpectralConv2d` 构造阶段条件 `nlat < 2 or nlon < 2 or lmax > nlat or (mmax > min(lmax, nlon // 2 + 1))` 成立时抛出 `ValueError`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`
- `SphericalSpectralConv2d` 构造阶段条件 `grid not in ('equiangular', 'legendre-gauss')` 成立时抛出 `ValueError`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.fft-components`。

- `src/onescience/modules/fft/spherical_spectral_conv.py`

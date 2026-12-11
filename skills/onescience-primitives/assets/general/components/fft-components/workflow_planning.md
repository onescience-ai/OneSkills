# description

FFT 分发和球面谱卷积组件。

# when_to_use

选择 `SphericalSpectralConv2d` 所属实现时，需要按任务数据和预期输出核对下列条件。

根据网格选择 FFT 或球面谱组件，验证正逆变换与保留模态。

# inputs

规则网格或球面场，提供变换维、模式或球面谱配置。

`SphericalSpectralConv2d.forward` 的形参包括 `x`。`src/onescience/modules/fft/spherical_spectral_conv.py:52`

# outputs

频谱、逆变换场或经球面谱卷积的场。

`SphericalSpectralConv2d.forward` 的源码返回分支包括 `output if self.bias is None else output + self.bias`。`src/onescience/modules/fft/spherical_spectral_conv.py:52`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 根据网格选择 FFT 或球面谱组件，验证正逆变换与保留模态。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

选择与边界、物理轴和频谱表示相符的变换。

- `SphericalSpectralConv2d` 构造阶段条件 `isinstance(value, bool) or not isinstance(value, int) or value < 1` 成立时抛出 `ValueError`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`
- `SphericalSpectralConv2d` 构造阶段条件 `nlat < 2 or nlon < 2 or lmax > nlat or (mmax > min(lmax, nlon // 2 + 1))` 成立时抛出 `ValueError`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`
- `SphericalSpectralConv2d` 构造阶段条件 `grid not in ('equiangular', 'legendre-gauss')` 成立时抛出 `ValueError`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`SphericalSpectralConv2d.forward` 的形参包括 `x`。`src/onescience/modules/fft/spherical_spectral_conv.py:52`

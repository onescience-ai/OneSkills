# component_info

频谱卷积、因式分解 Fourier、小波核及群谱算子。

实现入口包括 `MultiWaveletTransform1D`, `MultiWaveletTransform2D`, `MultiWaveletTransform3D`, `WaveletFourierKernel1D`, `WaveletFourierKernel2D`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

选择与边界相符的变换，在已知频率基准上检查模态截断和逆变换形状。

- `MultiWaveletTransform1D.forward` 调用的对象成员包括 `wavelet_transform`、`A`、`B`、`C`、`T0`、`evenOdd`。`src/onescience/modules/fourier/MultiWaveletTransform.py:63`
- `MultiWaveletTransform2D.forward` 调用的对象成员包括 `wavelet_transform`、`A`、`B`、`C`、`T0`、`evenOdd`。`src/onescience/modules/fourier/MultiWaveletTransform.py:164`
- `MultiWaveletTransform3D.forward` 调用的对象成员包括 `wavelet_transform`、`A`、`B`、`C`、`T0`、`evenOdd`。`src/onescience/modules/fourier/MultiWaveletTransform.py:271`
- `WaveletFourierKernel2D.forward` 调用的对象成员包括 `Lo`。`src/onescience/modules/fourier/WaveletFourierKernel.py:92`
- `WaveletFourierKernel3D.forward` 调用的对象成员包括 `Lo`。`src/onescience/modules/fourier/WaveletFourierKernel.py:153`
- `WaveletSpatialKernel2D.forward` 调用的对象成员包括 `conv`、`Lo`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:37`
- `WaveletSpatialKernel3D.forward` 调用的对象成员包括 `conv`、`Lo`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:87`

# input_schema

规则网格特征和截断模态；群谱、小波分支另用自己的表示组织。

- `MultiWaveletTransform1D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:63`
- `MultiWaveletTransform2D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:164`
- `MultiWaveletTransform3D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:271`
- `WaveletFourierKernel1D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/WaveletFourierKernel.py:42`
- `WaveletFourierKernel2D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/WaveletFourierKernel.py:92`
- `WaveletFourierKernel3D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/WaveletFourierKernel.py:153`
- `WaveletSpatialKernel2D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:37`
- `WaveletSpatialKernel3D.forward` 的形参包括 `x`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:87`
- `SpectralConv1d.forward` 的形参包括 `x`。`src/onescience/modules/fourier/ffno_layers.py:58`

# output_schema

在频域或小波域混合后恢复的特征。

- `MultiWaveletTransform1D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:63`
- `MultiWaveletTransform2D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:164`
- `MultiWaveletTransform3D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/MultiWaveletTransform.py:271`
- `WaveletFourierKernel1D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/WaveletFourierKernel.py:42`
- `WaveletFourierKernel2D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/WaveletFourierKernel.py:92`
- `WaveletFourierKernel3D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/WaveletFourierKernel.py:153`
- `WaveletSpatialKernel2D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:37`
- `WaveletSpatialKernel3D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:87`
- `SpectralConv1d.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fourier/ffno_layers.py:58`

# parameters

模态数与 Fourier 对应的空间轴配套。小波核另有层级和区域布局参数。

- `MultiWaveletTransform1D` 的构造或函数参数包括 `k=3`、`alpha=5`、`L=0`、`c=1`、`base='legendre'`、`initializer=None`。`src/onescience/modules/fourier/MultiWaveletTransform.py:13`
- `MultiWaveletTransform2D` 的构造或函数参数包括 `k=3`、`alpha=5`、`L=0`、`c=1`、`base='legendre'`、`initializer=None`。`src/onescience/modules/fourier/MultiWaveletTransform.py:102`
- `MultiWaveletTransform3D` 的构造或函数参数包括 `k=3`、`alpha=5`、`L=0`、`c=1`、`base='legendre'`、`initializer=None`。`src/onescience/modules/fourier/MultiWaveletTransform.py:212`
- `WaveletFourierKernel1D` 的构造或函数参数包括 `k`、`alpha`、`c=1`、`nl=1`、`initializer=None`。`src/onescience/modules/fourier/WaveletFourierKernel.py:7`
- `WaveletFourierKernel2D` 的构造或函数参数包括 `k`、`alpha`、`c=1`、`nl=1`、`initializer=None`。`src/onescience/modules/fourier/WaveletFourierKernel.py:56`
- `WaveletFourierKernel3D` 的构造或函数参数包括 `k`、`alpha`、`c=1`、`nl=1`、`initializer=None`。`src/onescience/modules/fourier/WaveletFourierKernel.py:111`
- `WaveletSpatialKernel2D` 的构造或函数参数包括 `k`、`alpha`、`c=1`、`nl=1`、`initializer=None`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:4`
- `WaveletSpatialKernel3D` 的构造或函数参数包括 `k`、`alpha`、`c=1`、`nl=1`、`initializer=None`。`src/onescience/modules/fourier/WaveletSpatialKernel.py:55`
- `SpectralConv1d` 的构造或函数参数包括 `in_channels`、`out_channels`、`modes1`。`src/onescience/modules/fourier/ffno_layers.py:10`
- `SpectralConv2d` 的构造或函数参数包括 `in_dim`、`out_dim`、`modes_x`、`modes_y`。`src/onescience/modules/fourier/ffno_layers.py:74`

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`。

OneScience 内部导入包括 `onescience.modules.equivariant`、`onescience.modules.utils`。

# usage_and_risks

核对维度、实数频谱组织、保留模态数和边界条件。

频带参数跟随具体实现的轴顺序。训练网格分辨率变化时需要核对模态范围和坐标尺度。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.spectral-operator-components`。

- `src/onescience/modules/fourier/MultiWaveletTransform.py`
- `src/onescience/modules/fourier/WaveletFourierKernel.py`
- `src/onescience/modules/fourier/WaveletSpatialKernel.py`
- `src/onescience/modules/fourier/ffno_layers.py`
- `src/onescience/modules/fourier/fno_layers.py`
- `src/onescience/modules/fourier/fnofourier.py`
- `src/onescience/modules/fourier/group_spectral.py`

# launch

根据数据空间和尺度选择 Fourier 或小波实现。构造前核对模态数、频道宽度以及边界处理，卷积输入按对应实现组织。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.fourier.MultiWaveletTransform import MultiWaveletTransform1D
from onescience.modules.fourier.WaveletFourierKernel import WaveletFourierKernel1D
from onescience.modules.fourier.fno_layers import SpectralConv1d

print("onescience.modules.fourier.MultiWaveletTransform.MultiWaveletTransform1D", inspect.signature(MultiWaveletTransform1D))
print("onescience.modules.fourier.MultiWaveletTransform.MultiWaveletTransform1D.forward", inspect.signature(MultiWaveletTransform1D.forward))
print("onescience.modules.fourier.WaveletFourierKernel.WaveletFourierKernel1D", inspect.signature(WaveletFourierKernel1D))
print("onescience.modules.fourier.WaveletFourierKernel.WaveletFourierKernel1D.forward", inspect.signature(WaveletFourierKernel1D.forward))
print("onescience.modules.fourier.fno_layers.SpectralConv1d", inspect.signature(SpectralConv1d))
print("onescience.modules.fourier.fno_layers.SpectralConv1d.forward", inspect.signature(SpectralConv1d.forward))
PY
```

在一维规则场上检查 `SpectralConv1d` 的通道投影与原网格长度。`modes1` 应在实数 FFT 可用频带内。

```python
import torch
from onescience.modules.fourier.fno_layers import SpectralConv1d

layer = SpectralConv1d(in_channels=2, out_channels=3, modes1=4)
assert layer(torch.randn(1, 2, 16)).shape == (1, 3, 16)
```

# input_schema

SpectralConv1d 读取 (B,C,N)，其它维数对应各自空间轴。小波和群谱层还需尺度、表示及附加布局。

# runtime_interfaces

SpectralConv1d 的输出为 (B,out_channels,N)。MultiWaveletTransform 各维版本及小波核按所选多尺度表征处理输入。

- `modules.fourier.MultiWaveletTransform.MultiWaveletTransform1D` 的调用边界为 `forward(self, x)`。`src/onescience/modules/fourier/MultiWaveletTransform.py:13`
- `modules.fourier.WaveletFourierKernel.WaveletFourierKernel1D` 的调用边界为 `forward(self, x)`。`src/onescience/modules/fourier/WaveletFourierKernel.py:7`
- `modules.fourier.fno_layers.SpectralConv1d` 的调用边界为 `forward(self, x)`。`src/onescience/modules/fourier/fno_layers.py:10`

# main_functions

谱层计算实 FFT，经保留模态上的复数权重混合后逆变换。小波层使用尺度分解、核变换与重建。

# execution_resources

依赖 PyTorch FFT。小网格可在 CPU 检查频带及空间尺寸，多维频谱和每层通道决定内存。

# operation_limits

modes1 等参数不能超过实际频带。改变分辨率或边界条件时，验证低频基准以及恢复后的空间轴。

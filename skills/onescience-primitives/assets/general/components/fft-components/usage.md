# launch

球面谱卷积由球面网格分辨率和模式截断确定。调用前使输入纬度、经度轴对齐变换对象，输出按配置的网格读取。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.fft.spherical_spectral_conv import SphericalSpectralConv2d

print("onescience.modules.fft.spherical_spectral_conv.SphericalSpectralConv2d", inspect.signature(SphericalSpectralConv2d))
print("onescience.modules.fft.spherical_spectral_conv.SphericalSpectralConv2d.forward", inspect.signature(SphericalSpectralConv2d.forward))
PY
```

# input_schema

SphericalSpectralConv2d 的输入需匹配球面变换网格、纬经轴及谱模式设置。通道和网格来自其构造配置。

# runtime_interfaces

forward 对球面谱特征进行混合，将结果恢复到设定的输出空间。用所选变换对象核对输出分辨率。

- `modules.fft.spherical_spectral_conv.SphericalSpectralConv2d` 的调用边界为 `forward(self, x)`。`src/onescience/modules/fft/spherical_spectral_conv.py:16`

# main_functions

球面正变换生成模式，谱权重混合所保留模态，逆变换还原场。

# execution_resources

需要 PyTorch 和所用球面谱后端。纬经网格和模态通道增加时，变换缓存和谱输出占用更多内存。

# operation_limits

经纬方向或网格类型错配会改变物理模式。先用已知模式检验正逆变换、模态截断与恢复的网格。

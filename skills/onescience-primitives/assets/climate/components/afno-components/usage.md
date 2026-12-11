# launch

先按上层 FourCastNet 的 patch 和隐藏通道配置构造 OneAFNO。检查具体 style 的输入布局和 Fourier 实现，再把分块 token 传给 forward。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.afno.oneafno import OneAFNO
from onescience.modules.afno.fourcastnetafno import FourCastNetAFNO2D

print("onescience.modules.afno.oneafno.OneAFNO", inspect.signature(OneAFNO))
print("onescience.modules.afno.oneafno.OneAFNO.forward", inspect.signature(OneAFNO.forward))
print("onescience.modules.afno.fourcastnetafno.FourCastNetAFNO2D", inspect.signature(FourCastNetAFNO2D))
print("onescience.modules.afno.fourcastnetafno.FourCastNetAFNO2D.forward", inspect.signature(FourCastNetAFNO2D.forward))
PY
```

用小型 NHWC patch 网格验证注册入口。`hidden_size` 必须能被 `num_blocks` 整除。

```python
import torch
from onescience.modules.afno.oneafno import OneAFNO

operator = OneAFNO(style="FourCastNetAFNO2D", hidden_size=8, num_blocks=2)
x = torch.randn(1, 8, 8, 8)
assert operator(x).shape == x.shape
```

# input_schema

FourCastNetAFNO2D 接收 (B,H_patch,W_patch,C)，C=hidden_size 且可被 num_blocks 整除。H_patch、W_patch 来自 patch 嵌入。

# runtime_interfaces

OneAFNO(style="FourCastNetAFNO2D", **kwargs) 实例化底层层。forward(x) 返回同形 patch 特征。

- `modules.afno.oneafno.OneAFNO` 的调用边界为 `forward(self, x)`。`src/onescience/modules/afno/oneafno.py:12`
- `modules.afno.fourcastnetafno.FourCastNetAFNO2D` 的调用边界为 `forward(self, x)`。`src/onescience/modules/afno/fourcastnetafno.py:6`

# main_functions

二维实 FFT 后在通道块上乘复数权重，按 hard_thresholding_fraction 截断模式并执行软阈值，再逆变换和残差相加。

# execution_resources

依赖 PyTorch FFT；频谱和块内中间表示的开销随 patch 网格和 C 增长。先用小 NHWC 张量验证注册路径。

# operation_limits

如果接的是 NCHW 天气场，要由上游完成 patch 嵌入和转轴。检查 hidden_size 与数值 dtype，输出仍是 token 特征。

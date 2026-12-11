# launch

根据空间维数选择规则网格入口。KNO1D 和 KNO2D 返回预测和重建，Navier–Stokes 变体以点坐标和特征进入。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.kno.kno import KNO1D
from onescience.models.kno.kno import KNO2D
from onescience.models.kno.kno import KNO2DNavierStokes

print("onescience.models.kno.kno.KNO1D", inspect.signature(KNO1D))
print("onescience.models.kno.kno.KNO1D.forward", inspect.signature(KNO1D.forward))
print("onescience.models.kno.kno.KNO2D", inspect.signature(KNO2D))
print("onescience.models.kno.kno.KNO2D.forward", inspect.signature(KNO2D.forward))
print("onescience.models.kno.kno.KNO2DNavierStokes", inspect.signature(KNO2DNavierStokes))
print("onescience.models.kno.kno.KNO2DNavierStokes.forward", inspect.signature(KNO2DNavierStokes.forward))
PY
```

# input_schema

KNO1D/KNO2D 的输入按传入的 encoder/decoder 约定组织。编码层输出采用通道末维，进入谱层前转为通道优先。KNO2DNavierStokes 以 fx=(B,H×W,C_in) 重排为规则网格，pos 为兼容其他算子保留的参数。

# runtime_interfaces

前两者返回预测和重建的二元组。Navier–Stokes 变体返回 (B,NumPoints,output_channels) 的点预测。

- `models.kno.kno.KNO1D` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/kno/kno.py:20`
- `models.kno.kno.KNO2D` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/kno/kno.py:62`
- `models.kno.kno.KNO2DNavierStokes` 的调用边界为 `forward(self, pos: torch.Tensor, fx: torch.Tensor)`。`src/onescience/models/kno/kno.py:109`

# main_functions

编码器将场变换到潜空间，Koopman 谱层推进，再由解码器恢复。重建路径与未来预测分别用于验证。

# execution_resources

需要 PyTorch FFT。网格、可用模态及隐藏宽度决定开销。小规模测试先对齐重建和预测张量位置。

# operation_limits

截断模态不能超出输入频带。点数相同而点顺序不同会使网格重排错误，先检验坐标排列再比较闭环误差。

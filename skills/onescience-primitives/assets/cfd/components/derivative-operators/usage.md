# launch

差分和 Fourier 接收通道优先场，自动微分接收连接计算图的坐标和场。以下线性场示例检查差分尺度与内点输出。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.derivative.autograd_derivative import AutogradDerivative
from onescience.modules.derivative.finite_difference import FiniteDifference
from onescience.modules.derivative.fourier_derivative import FourierDerivative
from onescience.modules.derivative.onederivative import OneDerivative

print("onescience.modules.derivative.autograd_derivative.AutogradDerivative", inspect.signature(AutogradDerivative))
print("onescience.modules.derivative.autograd_derivative.AutogradDerivative.forward", inspect.signature(AutogradDerivative.forward))
print("onescience.modules.derivative.finite_difference.FiniteDifference", inspect.signature(FiniteDifference))
print("onescience.modules.derivative.finite_difference.FiniteDifference.forward", inspect.signature(FiniteDifference.forward))
print("onescience.modules.derivative.fourier_derivative.FourierDerivative", inspect.signature(FourierDerivative))
print("onescience.modules.derivative.fourier_derivative.FourierDerivative.forward", inspect.signature(FourierDerivative.forward))
print("onescience.modules.derivative.onederivative.OneDerivative", inspect.signature(OneDerivative))
print("onescience.modules.derivative.onederivative.OneDerivative.forward", inspect.signature(OneDerivative.forward))
PY
```

以下代码检查最小输入的输出形状或解析值。

```python
import torch
from onescience.modules.derivative.finite_difference import FiniteDifference

x = torch.arange(8, dtype=torch.float32) * 0.25
u = x.reshape(1, 1, -1)
(du_dx,) = FiniteDifference(dx=0.25, order=1)(u)
torch.testing.assert_close(du_dx[..., 1:-1], torch.ones_like(du_dx[..., 1:-1]))
```

仓库脚本用解析函数检查差分、FFT 和自动微分的一阶与二阶结果。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/cfd/DerivativeOperator
python test_derivative.py
```

# input_schema

差分/FFT 输入为 (B,C,*space)，dx 或 domain_length 逐空间轴提供；自动微分输入 u 与参与前向的 coords，后者需 requires_grad=True。

# runtime_interfaces

OneDerivative 透传 style 对应的输入。网格方法返回逐轴同形导数；自动微分返回每轴 (B,1) 的向量–雅可比结果。

- `modules.derivative.autograd_derivative.AutogradDerivative` 的调用边界为 `forward(self, u: torch.Tensor, coords: torch.Tensor)`。`src/onescience/modules/derivative/autograd_derivative.py:7`
- `modules.derivative.finite_difference.FiniteDifference` 的调用边界为 `forward(self, u: torch.Tensor)`。`src/onescience/modules/derivative/finite_difference.py:22`
- `modules.derivative.fourier_derivative.FourierDerivative` 的调用边界为 `forward(self, u: torch.Tensor)`。`src/onescience/modules/derivative/fourier_derivative.py:7`
- `modules.derivative.onederivative.OneDerivative` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/derivative/onederivative.py:21`

# main_functions

差分一阶、二阶用三点模板和 replicate padding；FFT 乘 (ik)^order；自动微分通过梯度列提取纯一阶或二阶项。

# execution_resources

PyTorch CPU 可用线性或正弦解析场验证。导数进入损失时保留梯度图，网格精度需用目标 dtype 验证。

# operation_limits

多通道 u 会把输出通道贡献合并，逐分量求导应先选分量。FFT 要求周期性，奇数长度另验频率顺序。差分边缘误差单独看。

- 差分边缘使用 replicate padding。频域路线需检查实际周期长度和波数轴。自动微分的 coords 要求在生成 u 时参与计算，u.detach() 后不能恢复该关联。

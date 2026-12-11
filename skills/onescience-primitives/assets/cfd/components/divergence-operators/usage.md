# launch

按网格、边界和输入是否可微选择算子。各空间轴与向量分量应一一对应。仓库示例包含解析散度测试。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.divergence.finite_difference_div import FiniteDifferenceDivergence
from onescience.modules.divergence.finite_volume_div import FiniteVolumeDivergence
from onescience.modules.divergence.fourier_div import FourierDivergence
from onescience.modules.divergence.autograd_div import AutogradDivergence

print("onescience.modules.divergence.finite_difference_div.FiniteDifferenceDivergence", inspect.signature(FiniteDifferenceDivergence))
print("onescience.modules.divergence.finite_difference_div.FiniteDifferenceDivergence.forward", inspect.signature(FiniteDifferenceDivergence.forward))
print("onescience.modules.divergence.finite_volume_div.FiniteVolumeDivergence", inspect.signature(FiniteVolumeDivergence))
print("onescience.modules.divergence.finite_volume_div.FiniteVolumeDivergence.forward", inspect.signature(FiniteVolumeDivergence.forward))
print("onescience.modules.divergence.fourier_div.FourierDivergence", inspect.signature(FourierDivergence))
print("onescience.modules.divergence.fourier_div.FourierDivergence.forward", inspect.signature(FourierDivergence.forward))
print("onescience.modules.divergence.autograd_div.AutogradDivergence", inspect.signature(AutogradDivergence))
print("onescience.modules.divergence.autograd_div.AutogradDivergence.forward", inspect.signature(AutogradDivergence.forward))
PY
```

仓库脚本比较四种实现的解析散度，并覆盖无散度场。先按需切换到已安装 OneScience 的环境。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/cfd/DivergenceOperator
python test_divergence.py
```

# input_schema

规则网格准备与空间轴对应的向量分量，差分/有限体积提供 dx，Fourier 提供周期长度。自动微分传入可微坐标和依赖它的向量值。

- 网格接口用 (B,D,*space)。有限体积路线要求 D 等于空间维数，每条轴的间距在 dx 中对应给出，输出为 (B,1,*space)。

# runtime_interfaces

OneDivergence 注册 FiniteDifference、FourierDerivative、AutogradDerivative、FiniteVolume。各自前向返回沿分量和对应轴求和得到的标量散度场。

- `modules.divergence.finite_difference_div.FiniteDifferenceDivergence` 的调用边界为 `forward(self, v: torch.Tensor)`。`src/onescience/modules/divergence/finite_difference_div.py:19`
- `modules.divergence.finite_volume_div.FiniteVolumeDivergence` 的调用边界为 `forward(self, v: torch.Tensor)`。`src/onescience/modules/divergence/finite_volume_div.py:8`
- `modules.divergence.fourier_div.FourierDivergence` 的调用边界为 `forward(self, v: torch.Tensor)`。`src/onescience/modules/divergence/fourier_div.py:7`
- `modules.divergence.autograd_div.AutogradDivergence` 的调用边界为 `forward(self, v: torch.Tensor, coords: torch.Tensor)`。`src/onescience/modules/divergence/autograd_div.py:5`

# main_functions

差分在网格上离散各轴偏导，FFT 沿周期轴求导，有限体积采用面通量收支，Autograd 路线使用坐标梯度。

# execution_resources

PyTorch CPU 可运行解析测试。检查时用有已知散度的线性场或周期场，并透视无散度场。

# operation_limits

轴序、网格间距和向量通道必须一一对应。有限体积验收时额外核对积分和边界通量，FFT 使用周期边界。

- 有限体积内侧面用相邻单元平均，边界面使用临近单元值。这一边界定义直接影响通量积分检查。

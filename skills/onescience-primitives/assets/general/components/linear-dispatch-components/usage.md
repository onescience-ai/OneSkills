# launch

OneLinear 根据 style 构造底层线性层，形参按目标类选择。宽度、偏置和初始化以所选体为准，通常由骨干在构造时配置。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.linear.onelinear import OneLinear
from onescience.modules.linear.protenixlinear import ProtenixLinear
from onescience.modules.linear.protenixlinear import ProtenixLinearNoBias

print("onescience.modules.linear.onelinear.OneLinear", inspect.signature(OneLinear))
print("onescience.modules.linear.onelinear.OneLinear.forward", inspect.signature(OneLinear.forward))
print("onescience.modules.linear.protenixlinear.ProtenixLinear", inspect.signature(ProtenixLinear))
print("onescience.modules.linear.protenixlinear.ProtenixLinear.forward", inspect.signature(ProtenixLinear.forward))
print("onescience.modules.linear.protenixlinear.ProtenixLinearNoBias", inspect.signature(ProtenixLinearNoBias))
PY
```

以下构造无偏置的注册 style，并检查特征末维从 4 投影到 2。

```python
import torch
from onescience.modules.linear.onelinear import OneLinear

layer = OneLinear(style="ProtenixLinearNoBias", in_features=4, out_features=2)
assert layer(torch.randn(3, 5, 4)).shape == (3, 5, 2)
assert layer.bias is None
```

ProtenixLinearNoBias 依赖 OpenFold 的初始化组件。环境中若安装了 DeepSpeed，该导入还会检查 DeepSpeed 扩展。执行示例前需要匹配的 PyTorch 与 DeepSpeed 版本。

# input_schema

OneLinear 接收注册的 style 及宽度参数，输入最后一维须等于选定实现的 in_features。

# runtime_interfaces

OneLinear.forward 透传给底层线性算子。ProtenixLinearNoBias 输出具有 out_features 的末维；bias 配置由相应底层类决定。

- `modules.linear.onelinear.OneLinear` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/linear/onelinear.py:18`
- `modules.linear.protenixlinear.ProtenixLinear` 的调用边界为 `forward(self, input: torch.Tensor)`。`src/onescience/modules/linear/protenixlinear.py:16`
- `modules.linear.protenixlinear.ProtenixLinearNoBias` 的调用边界为 `__init__(self, in_features: int, out_features: int, **kwargs)`。`src/onescience/modules/linear/protenixlinear.py:82`

# main_functions

统一层管理 style 分发。底层负责矩阵投影、所选初始化与可选偏置，模块属性可转发到该实现。

# execution_resources

需要 PyTorch 和所选线性类的导入依赖。如果环境安装 DeepSpeed，OpenFold 的探测路径要求它与 PyTorch 兼容。

- 本机的共享 CPU PyTorch 实测可导入 OneLinear 包装器。实例化 ProtenixLinearNoBias 还会触发 OpenFold 对 DeepSpeed 的探测，本机这一步遇到版本不兼容。

# operation_limits

未知 style 会在注册查找时失败。切换初始化或偏置前检查 checkpoint 里的参数形状和是否存在 bias。

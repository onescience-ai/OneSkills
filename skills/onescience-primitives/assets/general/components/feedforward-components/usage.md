# launch

常规模型用通道末维的全连接网络，图和分布式变体由各自的特征 layout 配置。核对输入输出宽度、激活和图批次顺序。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.mlp.MLP import StandardMLP
from onescience.modules.mlp.MLP import SimpleMLP
from onescience.modules.mlp.fully_connected import FullyConnectedNet

print("onescience.modules.mlp.MLP.StandardMLP", inspect.signature(StandardMLP))
print("onescience.modules.mlp.MLP.StandardMLP.forward", inspect.signature(StandardMLP.forward))
print("onescience.modules.mlp.MLP.SimpleMLP", inspect.signature(SimpleMLP))
print("onescience.modules.mlp.fully_connected.FullyConnectedNet", inspect.signature(FullyConnectedNet))
print("onescience.modules.mlp.fully_connected.FullyConnectedNet.forward", inspect.signature(FullyConnectedNet.forward))
PY
```

# input_schema

标准 MLP 与 FullyConnectedNet 使用通道末维的张量。图、群等变及分布式变体使用各自的通道和分片布局。

# runtime_interfaces

StandardMLP、SimpleMLP 或 FullyConnectedNet 映射到配置的输出宽度，门控或超网络分支按定义返回特征或参数。

- `modules.mlp.MLP.StandardMLP` 的调用边界为 `forward(self, x: torch.Tensor, return_intermediate: bool=False)`。`src/onescience/modules/mlp/MLP.py:8`
- `modules.mlp.MLP.SimpleMLP` 的调用边界为 `__init__(self, input_dim: int, hidden_dims: List[int], output_dim: int, activation: str='relu', dropout_rate: float=0.0)`。`src/onescience/modules/mlp/MLP.py:515`
- `modules.mlp.fully_connected.FullyConnectedNet` 的调用边界为 `forward(self, x: Tensor)`。`src/onescience/modules/mlp/fully_connected.py:126`

# main_functions

逐层投影与激活更新最后一维；带残差、门控和分片的实现通过对应路径组合。

# execution_resources

常规层只需 PyTorch。分布式或融合层另需对应运行环境，检查同形张量时固定 dtype 与评估模式。

# operation_limits

不同 MLP 不保证保留输入宽度。替换时匹配激活、残差条件、分片组织和 checkpoint 参数。

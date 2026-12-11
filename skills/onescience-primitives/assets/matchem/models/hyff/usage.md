# launch

从模型配置构建 HyFF，或从配套权重恢复。周期单点示例需要原子结构、权重及正确的晶胞，核查短程和显式物理项启用状态。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.hyff.factory import build_model
from onescience.models.hyff.weights import load_model
from onescience.models.hyff.potential import CustomPotential

print("onescience.models.hyff.factory.build_model", inspect.signature(build_model))
print("onescience.models.hyff.weights.load_model", inspect.signature(load_model))
print("onescience.models.hyff.potential.CustomPotential", inspect.signature(CustomPotential))
PY
```

单点命令接收位置参数 structure，可用 --weights 指定权重文件或目录。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/hyff/inference
python single_point.py --help
```

# input_schema

输入需描述原子、晶胞与周期边界，并与配置的物种映射和短程、长程设置一致。

# runtime_interfaces

factory.build_model(config) 根据配置构造势。weights.load_model(weights, device) 恢复配套权重，单点由仓库脚本接收 ASE 结构。

- `models.hyff.factory.build_model` 的调用边界为 `build_model(config)`。`src/onescience/models/hyff/factory.py:21`
- `models.hyff.weights.load_model` 的调用边界为 `load_model(weights, device='cpu')`。`src/onescience/models/hyff/weights.py:220`
- `models.hyff.potential.CustomPotential` 的调用边界为 `__init__(self, cutoff: float=6.0, *, max_z: int=118, include_element_offset: bool=True)`。`src/onescience/models/hyff/potential.py:14`

# main_functions

短程模型更新邻域表示，CustomPotential 合成相应显式物理项和读出。长程分支依晶胞与周期拓扑工作。

# execution_resources

需要 PyTorch、读结构的 ASE 及兼容的势权重。显式长程的网格或拓扑设置影响内存，CPU 小结构可先验证所需输出。

# operation_limits

核对所选配置是否启用目标物理项。检查周期边界位置的连续性，用能量差分对照力时保持晶胞和邻居约定一致。

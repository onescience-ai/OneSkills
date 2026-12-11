# launch

ORB 的权重入口应与直接或保守回归头匹配。单点脚本还需要同版本图构建、ASE 可读结构及正确的单位。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.orb.forcefield.pretrained import load_model_for_inference
from onescience.models.orb.forcefield.models.direct_regressor import DirectForcefieldRegressor
from onescience.models.orb.forcefield.models.conservative_regressor import ConservativeForcefieldRegressor

print("onescience.models.orb.forcefield.pretrained.load_model_for_inference", inspect.signature(load_model_for_inference))
print("onescience.models.orb.forcefield.models.direct_regressor.DirectForcefieldRegressor", inspect.signature(DirectForcefieldRegressor))
print("onescience.models.orb.forcefield.models.direct_regressor.DirectForcefieldRegressor.forward", inspect.signature(DirectForcefieldRegressor.forward))
print("onescience.models.orb.forcefield.models.conservative_regressor.ConservativeForcefieldRegressor", inspect.signature(ConservativeForcefieldRegressor))
print("onescience.models.orb.forcefield.models.conservative_regressor.ConservativeForcefieldRegressor.forward", inspect.signature(ConservativeForcefieldRegressor.forward))
PY
```

用 --checkpoint 和 --input 指定同版本权重和原子结构。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/orb/inference
python single_point.py --help
```

# input_schema

ASE 结构或图数据需要匹配权重规定的物种、图半径与周期边。结构重新排序时保留原子索引。

# runtime_interfaces

load_model_for_inference 恢复用于推理的模型。DirectForcefieldRegressor 与 ConservativeForcefieldRegressor 的输出按各自物理头读取。

- `models.orb.forcefield.pretrained.load_model_for_inference` 的调用边界为 `load_model_for_inference(model: DirectForcefieldRegressor | ConservativeForcefieldRegressor, weights_path: str, device: torch.device | str | None=None, precision: str='float32-high', compile: bool | None=None)`。`src/onescience/models/orb/forcefield/pretrained.py:41`
- `models.orb.forcefield.models.direct_regressor.DirectForcefieldRegressor` 的调用边界为 `forward(self, batch: AtomGraphs, *, compute_forces: bool=True, compute_stress: bool=True, fp64_energy: bool=True)`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:16`
- `models.orb.forcefield.models.conservative_regressor.ConservativeForcefieldRegressor` 的调用边界为 `forward(self, batch: AtomGraphs, *, compute_forces: bool=True, compute_stress: bool=True, fp64_energy: bool=True)`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`

# main_functions

图级能量读出对原子项进行合并，原子级力由直接头或保守路线给出。

# execution_resources

需要 PyTorch、相应图依赖、ASE 和 ORB checkpoint。图边规模、批结构数与是否需要导数决定开销。

# operation_limits

核对读取的 checkpoint 与直接或保守模型设计一致。只有相应导数定义下才能用有限差分检查力。

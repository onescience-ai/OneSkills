# launch

从 SevenNet 配置或检查点恢复模型。单点脚本使用结构和目标设备，选择多模态权重时另核对模态名与物种映射。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.sevennet.model_build import build_E3_equivariant_model
from onescience.models.sevennet.checkpoint import SevenNetCheckpoint

print("onescience.models.sevennet.model_build.build_E3_equivariant_model", inspect.signature(build_E3_equivariant_model))
print("onescience.models.sevennet.checkpoint.SevenNetCheckpoint", inspect.signature(SevenNetCheckpoint))
PY
```

用 --model 指定模型或检查点，--input 指定 ASE 结构。多模态权重还需选择 --modal。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/sevennet/inference
python single_point.py --help
```

# input_schema

用训练时物种映射、cutoff 和图坐标条件准备 ASE 结构或 AtomGraphData。多模态权重还需模态标识。

# runtime_interfaces

build_E3_equivariant_model 构建网络，SevenNetCheckpoint 管理恢复。单点示例从模型名或权重读出结构性质。

- `models.sevennet.model_build.build_E3_equivariant_model` 的调用边界为 `build_E3_equivariant_model(config: dict, parallel: bool=False)`。`src/onescience/models/sevennet/model_build.py:458`
- `models.sevennet.checkpoint.SevenNetCheckpoint` 的调用边界为 `__init__(self, checkpoint_path: Union[pathlib.Path, str])`。`src/onescience/models/sevennet/checkpoint.py:220`

# main_functions

等变交互沿原子邻域传播，图读出用于能量及配置对应的派生力和应力。

# execution_resources

要求 e3nn 至少 0.5.0，并与 PyTorch、图扩展和 checkpoint 匹配。单点可在计算设备选项允许时先验证小结构。

# operation_limits

多模态权重应明确 --modal。普通 checkpoint、部署产物和物种配置分别验收，保留原子顺序和物理量单位。

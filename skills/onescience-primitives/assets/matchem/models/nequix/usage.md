# launch

从检查点恢复 NequixTorch，再使用对应图构建器或仓库单点示例。输入结构须保留物种、晶胞和周期性。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.nequix.load import load_model
from onescience.models.nequix.model import NequixTorch

print("onescience.models.nequix.load.load_model", inspect.signature(load_model))
print("onescience.models.nequix.model.NequixTorch", inspect.signature(NequixTorch))
print("onescience.models.nequix.model.NequixTorch.forward", inspect.signature(NequixTorch.forward))
PY
```

单点命令使用 --model 指定本地 .pt 权重，--input 指定 ASE 可读结构。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/nequix/inference
python single_point.py --help
```

# input_schema

原子图要与 NequixTorch 使用的物种索引、有向边和周期位移定义一致。批处理时每个原子保持正确的结构归属。

- 针对周期数据，检查边索引、胞偏移和方向约定；禁止仅按原子数量重用其他构型的边列表。

# runtime_interfaces

load_model 从匹配版本的 .pt 恢复。NequixTorch.forward 给出结构预测接口，仓库单点脚本可直接消费 ASE 可读结构。

- `models.nequix.load.load_model` 的调用边界为 `load_model(path: str, use_kernel: bool=False)`。`src/onescience/models/nequix/load.py:45`
- `models.nequix.model.NequixTorch` 的调用边界为 `species`、`positions`、`edge_attr`、`edge_index`、`cell`、`n_node`、`n_edge`、`n_graph`。`src/onescience/models/nequix/model.py:490`

# main_functions

NequixTorchConvolution 按边方向和等变表示更新原子特征，再规约到对应结构。

# execution_resources

需要 PyTorch、e3nn 兼容环境及权重，ASE 用于脚本读取结构。邻域边数和嵌入宽度影响资源。

# operation_limits

原子或结构重新排列后使用正确图映射解释输出。更换等变后端和权重时先用同一构型检查结果。

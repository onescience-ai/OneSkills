# launch

cartTACE 与 e3nnTACE 使用各自的表示和权重。TensorModel 将 data 字典接入图构造、预测与导数读出。单点调用需准备结构及对应配置。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.tace.architectures.cartesian import cartTACE
from onescience.models.tace.architectures.e3nn import e3nnTACE
from onescience.models.tace.wrappers import TensorModel

print("onescience.models.tace.architectures.cartesian.cartTACE", inspect.signature(cartTACE))
print("onescience.models.tace.architectures.cartesian.cartTACE.forward", inspect.signature(cartTACE.forward))
print("onescience.models.tace.architectures.e3nn.e3nnTACE", inspect.signature(e3nnTACE))
print("onescience.models.tace.architectures.e3nn.e3nnTACE.forward", inspect.signature(e3nnTACE.forward))
print("onescience.models.tace.wrappers.TensorModel", inspect.signature(TensorModel))
print("onescience.models.tace.wrappers.TensorModel.forward", inspect.signature(TensorModel.forward))
PY
```

将 structure.xyz 和 /path/to/tace-checkpoint.pt 换成实际结构与权重。节点配置需匹配检查点的张量后端。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/tace/inference
python single_point.py --input structure.xyz --model /path/to/tace-checkpoint.pt --output predict.xyz --device cuda --batch_size 16
```

# input_schema

原子结构经对应后端构造成 data 和 graph，包含元素、位置、晶胞和有向边信息。选定属性决定 derivative 需求。

# runtime_interfaces

cartTACE 与 e3nnTACE 返回表示及读出合并字典。TensorModel.forward 从 data 组织图并按配置计算一、二阶导数。

- `models.tace.architectures.cartesian.cartTACE` 的调用边界为 `forward(self, data: Dict[str, torch.Tensor], graph)`。`src/onescience/models/tace/architectures/cartesian.py:27`
- `models.tace.architectures.e3nn.e3nnTACE` 的调用边界为 `forward(self, data: Dict[str, torch.Tensor], graph)`。`src/onescience/models/tace/architectures/e3nn.py:28`
- `models.tace.wrappers.TensorModel` 的调用边界为 `forward(self, data: Dict[str, torch.Tensor])`。`src/onescience/models/tace/wrappers.py:23`

# main_functions

prepare_graph 建立几何，representation 更新张量，readout_fn 给出基础量；TensorModel 可由基础量读出派生属性。

# execution_resources

PyTorch、e3nn或 Cartesian 后端和相应 checkpoint 必须匹配。显式长程以及高阶导数会增加内存。

# operation_limits

构造器要求目标属性中含 energy。导出的 .pt2 与目标硬件相关，应按 README 在目标设备重导出，能量和导数分别按单位验收。

- 输入 data 的导数请求由包装器解释。要核对力与能量梯度关系时保留对应的坐标计算图，不可在请求导数的前向外层无条件使用 no_grad。

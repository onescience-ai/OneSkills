# launch

本组覆盖激活、卷积与几何索引。张量层由模型通道和卷积维数构造，索引函数依赖合法图结构及节点编号。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.activations import Stan
from onescience.modules.layer.evolution.module import DoubleConv
from onescience.modules.layer.four_body_interaction import build_quadruplet_indices

print("onescience.modules.layer.activations.Stan", inspect.signature(Stan))
print("onescience.modules.layer.activations.Stan.forward", inspect.signature(Stan.forward))
print("onescience.modules.layer.evolution.module.DoubleConv", inspect.signature(DoubleConv))
print("onescience.modules.layer.evolution.module.DoubleConv.forward", inspect.signature(DoubleConv.forward))
print("onescience.modules.layer.four_body_interaction.build_quadruplet_indices", inspect.signature(build_quadruplet_indices))
PY
```

# input_schema

Stan 等激活消费浮点特征，DoubleConv 的通道和维度由父模型设定，图索引函数需要正确范围的邻接列表。

# runtime_interfaces

激活通常保持 shape，卷积类按 padding/stride 更新空间与通道，图函数返回供后续几何层消费的索引。

- `modules.layer.activations.Stan` 的调用边界为 `forward(self, x: Tensor)`。`src/onescience/modules/layer/activations.py:20`
- `modules.layer.evolution.module.DoubleConv` 的调用边界为 `forward(self, x)`。`src/onescience/modules/layer/evolution/module.py:6`
- `modules.layer.four_body_interaction.build_quadruplet_indices` 的调用边界为 `build_quadruplet_indices(edge_index: Tensor, cell_shifts: Tensor | None=None, *, num_nodes: int | None=None)`。`src/onescience/modules/layer/four_body_interaction.py:7`

# main_functions

这些层分别负责点运算、空间尺度变换或多体索引组织。通过实际调用路径给出 dtype、device 和物理轴。

# execution_resources

基础层用 PyTorch。部分图、融合和谱分支还有扩展依赖，独立检查与上层兼容性时可用算子支持的小输入。

# operation_limits

不能将一种插值或 padding 约定移植给所有子模块。图索引应随原邻边顺序校验，不使用张量长度代替拓扑检查。

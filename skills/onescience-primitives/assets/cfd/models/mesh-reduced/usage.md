# launch

Mesh_Reduced 构造粗细网格之间的映射，Sequence_Model 推进潜在历史。先把节点索引和插值权重固定，再运行编码、时序预测与恢复。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.mesh_reduced.mesh_reduced import Mesh_Reduced
from onescience.models.mesh_reduced.temporal_model import Sequence_Model

print("onescience.models.mesh_reduced.mesh_reduced.Mesh_Reduced", inspect.signature(Mesh_Reduced))
print("onescience.models.mesh_reduced.mesh_reduced.Mesh_Reduced.decode", inspect.signature(Mesh_Reduced.decode))
print("onescience.models.mesh_reduced.temporal_model.Sequence_Model", inspect.signature(Sequence_Model))
print("onescience.models.mesh_reduced.temporal_model.Sequence_Model.forward", inspect.signature(Sequence_Model.forward))
PY
```

# input_schema

encode/decode 都要求 x、edge_features、graph、position_mesh 和 position_pivotal。粗节点和原网格的映射须固定。

# runtime_interfaces

先 encode 得到潜在场，Sequence_Model.forward 用潜在历史与可选 context 进行时序预测，再 decode 恢复网格场。

- Sequence_Model.forward 的返回从时间维第 1 个位置开始，即 output[:,1:]。有 context 时先把编码后的 context 沿时间维拼到前面，应据此对齐目标历史。

- `models.mesh_reduced.mesh_reduced.Mesh_Reduced` 的调用边界为 `decode(self, x, edge_features, graph, position_mesh, position_pivotal)`。`src/onescience/models/mesh_reduced/mesh_reduced.py:8`
- `models.mesh_reduced.temporal_model.Sequence_Model` 的调用边界为 `forward(self, x, context=None)`。`src/onescience/models/mesh_reduced/temporal_model.py:12`

# main_functions

映射步骤返回特征、索引与插值权重。时序模型在粗节点组织下递推，恢复阶段使用同一图和对应位置。

# execution_resources

依赖 PyTorch 和仓库所用图扩展。粗节点数、历史帧及映射缓存决定时序和空间计算开销。

# operation_limits

更换网格后不可直接复用旧索引或权重。先检查压缩后直接恢复的误差，再测试时序和解码组合。

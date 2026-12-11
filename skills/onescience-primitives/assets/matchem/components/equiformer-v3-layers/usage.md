# launch

由 Equiformer 构造器提供球谐配置、旋转缓存、通道和径向设置。传入节点及边时保留边顺序与周期位移。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.equiformer_v3.transformer_block import TransBlockV3
from onescience.modules.layer.equiformer_v3.transformer_block import EquivariantGraphAttention

print("onescience.modules.layer.equiformer_v3.transformer_block.TransBlockV3", inspect.signature(TransBlockV3))
print("onescience.modules.layer.equiformer_v3.transformer_block.TransBlockV3.forward", inspect.signature(TransBlockV3.forward))
print("onescience.modules.layer.equiformer_v3.transformer_block.EquivariantGraphAttention", inspect.signature(EquivariantGraphAttention))
print("onescience.modules.layer.equiformer_v3.transformer_block.EquivariantGraphAttention.forward", inspect.signature(EquivariantGraphAttention.forward))
PY
```

# input_schema

TransBlockV3 和 EquivariantGraphAttention 需要图边、有向相对几何、球谐表示及与通道匹配的配置，由 Equiformer 骨干准备。

# runtime_interfaces

子模块按原子和边轴更新等变隐特征。完整模型输出的物理量由更上层读出头解释。

- `modules.layer.equiformer_v3.transformer_block.TransBlockV3` 的调用边界为 `forward(self, x, source_atomic_numbers, target_atomic_numbers, edge_distance, edge_index, edge_envelope_weight=None, batch=None)`。`src/onescience/modules/layer/equiformer_v3/transformer_block.py:570`
- `modules.layer.equiformer_v3.transformer_block.EquivariantGraphAttention` 的调用边界为 `forward(self, x, source_atomic_numbers, target_atomic_numbers, edge_distance, edge_index, edge_envelope_weight=None)`。`src/onescience/modules/layer/equiformer_v3/transformer_block.py:37`

# main_functions

边旋转在局部参考系计算表示和径向条件，图注意力聚合邻域信息。

# execution_resources

依赖 PyTorch、e3nn 等匹配的等变环境。资源随邻域边数与表示阶数增长，检查小图是否正确加载同一表示。

# operation_limits

将相对边方向、边序和 Wigner 旋转缓存成套处理。更换表示时先用等价旋转样本验证节点输出。

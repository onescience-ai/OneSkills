# launch

ORB 图模型使用这些函数把边或原子按索引聚合。调用方需明确索引行、目标段数和空段行为。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.orb.segment_ops import aggregate_nodes
from onescience.modules.layer.orb.segment_ops import segment_sum
from onescience.modules.layer.orb.segment_ops import segment_softmax

print("onescience.modules.layer.orb.segment_ops.aggregate_nodes", inspect.signature(aggregate_nodes))
print("onescience.modules.layer.orb.segment_ops.segment_sum", inspect.signature(segment_sum))
print("onescience.modules.layer.orb.segment_ops.segment_softmax", inspect.signature(segment_softmax))
PY
```

# input_schema

segment_* 使用被规约的特征、整数段索引和目标段数。aggregate_nodes 的图索引应绑定对应分区。

# runtime_interfaces

segment_sum 输出逐段求和结果，segment_softmax 把同一段内的权重归一。上层任务决定规约轴及输出大小。

- `modules.layer.orb.segment_ops.aggregate_nodes` 的调用边界为 `aggregate_nodes(tensor: torch.Tensor, n_node: torch.Tensor, reduction: str='mean', deterministic: bool=False)`。`src/onescience/modules/layer/orb/segment_ops.py:6`
- `modules.layer.orb.segment_ops.segment_sum` 的调用边界为 `segment_sum(data: torch.Tensor, segment_ids: torch.Tensor, num_segments: int)`。`src/onescience/modules/layer/orb/segment_ops.py:54`
- `modules.layer.orb.segment_ops.segment_softmax` 的调用边界为 `segment_softmax(data: torch.Tensor, segment_ids: torch.Tensor, num_segments: int, weights: torch.Tensor | None=None)`。`src/onescience/modules/layer/orb/segment_ops.py:64`

# main_functions

先按索引对值分组，再对段执行加法、极值或归一，支持组内的消息合并。

# execution_resources

需要 PyTorch。小张量即可测试重复索引、空段和精度，批量计算成本由被规约值数及段数决定。

# operation_limits

输出端检查空段语义、索引范围与 dtype。不可直接用最大观测索引推断所有期望段，保留图总数或目标节点数。

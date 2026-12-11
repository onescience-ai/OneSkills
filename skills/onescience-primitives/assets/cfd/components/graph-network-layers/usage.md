# launch

图网络阶段负责组织节点、边和跨层映射。使用分区版时先确保本地和全局编号有对应，消息传递按方向读取边。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.gnn_layers.bsms import BistrideGraphMessagePassing
from onescience.modules.layer.gnn_layers.bsms import WeightedEdgeConv
from onescience.modules.layer.gnn_layers.distributed_graph import DistributedGraph

print("onescience.modules.layer.gnn_layers.bsms.BistrideGraphMessagePassing", inspect.signature(BistrideGraphMessagePassing))
print("onescience.modules.layer.gnn_layers.bsms.BistrideGraphMessagePassing.forward", inspect.signature(BistrideGraphMessagePassing.forward))
print("onescience.modules.layer.gnn_layers.bsms.WeightedEdgeConv", inspect.signature(WeightedEdgeConv))
print("onescience.modules.layer.gnn_layers.bsms.WeightedEdgeConv.forward", inspect.signature(WeightedEdgeConv.forward))
print("onescience.modules.layer.gnn_layers.distributed_graph.DistributedGraph", inspect.signature(DistributedGraph))
PY
```

# input_schema

处理分支读取节点、边、拓扑和样本归属。BiStride 使用粗细层索引，DistributedGraph 还需要全局到局部映射。

# runtime_interfaces

BistrideGraphMessagePassing/WeightedEdgeConv 更新图表示，分区对象提供相应局部布局和通信相关字段。

- `modules.layer.gnn_layers.bsms.BistrideGraphMessagePassing` 的调用边界为 `forward(self, h, m_ids, m_gs, pos)`。`src/onescience/modules/layer/gnn_layers/bsms.py:9`
- `modules.layer.gnn_layers.bsms.WeightedEdgeConv` 的调用边界为 `forward(self, x, g, ew, aggragating=True)`。`src/onescience/modules/layer/gnn_layers/bsms.py:203`
- `modules.layer.gnn_layers.distributed_graph.DistributedGraph` 的调用边界为 `__init__(self, global_offsets: torch.Tensor, global_indices: torch.Tensor, partition_size: int, graph_partition_group_name: str=None, graph_partition: Optional[GraphPartition]=None)`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`

# main_functions

节点、边消息按方向收集和规约，粗化或恢复以图层级对应表为准。

# execution_resources

需要 PyTorch 和所选 DGL、PyG 或分布式图后端。小图适于核对邻接和归属，规模扩大时监控边数与分区通信。

# operation_limits

避免改变边顺序却保留旧权重或索引。对同一小图的不同分区或节点排列做等价检查。

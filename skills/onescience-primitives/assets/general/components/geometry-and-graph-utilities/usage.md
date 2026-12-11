# launch

分布式处理器用这些图对象和分区函数管理邻接与索引映射。使用前由调用方确定通信组、边编号和本地节点顺序。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.utils.distributed_graph import DistributedGraph
from onescience.modules.utils.graph import CuGraphCSC
from onescience.modules.utils.distributed_graph import partition_graph_nodewise

print("onescience.modules.utils.distributed_graph.DistributedGraph", inspect.signature(DistributedGraph))
print("onescience.modules.utils.graph.CuGraphCSC", inspect.signature(CuGraphCSC))
print("onescience.modules.utils.distributed_graph.partition_graph_nodewise", inspect.signature(partition_graph_nodewise))
PY
```

# input_schema

图对象构造使用边、节点数量、划分信息和全局编号。小波及几何辅助函数各使用其坐标、阶数或连续物理量。

# runtime_interfaces

DistributedGraph、CuGraphCSC 管理分布式或特定邻接存储，partition_graph_nodewise 等给出局部划分和映射。

- `modules.utils.distributed_graph.DistributedGraph` 的调用边界为 `__init__(self, global_offsets: torch.Tensor, global_indices: torch.Tensor, partition_size: int, graph_partition_group_name: str=None, graph_partition: Optional[GraphPartition]=None)`。`src/onescience/modules/utils/distributed_graph.py:571`
- `modules.utils.graph.CuGraphCSC` 的调用边界为 `offsets`、`indices`、`num_src_nodes`、`num_dst_nodes`、`ef_indices`、`reverse_graph_bwd`、`cache_graph`、`partition_size` 等项。`src/onescience/modules/utils/graph.py:32`
- `modules.utils.distributed_graph.partition_graph_nodewise` 的调用边界为 `partition_graph_nodewise(global_offsets: torch.Tensor, global_indices: torch.Tensor, partition_size: int, partition_rank: int, device: torch.device)`。`src/onescience/modules/utils/distributed_graph.py:380`

# main_functions

按边方向和节点划分组织邻接，构造供消息传递使用的索引、节点归属和通信元信息。

# execution_resources

需要匹配的图与通信环境，几何辅助可能依赖 SciPy 或 NumPy。先用少量节点对照显式邻接。

# operation_limits

图重排或分区后不可丢弃编号映射。相同节点数不代表同一图，核对跨分区边和局部节点顺序。

# launch

由 MeshGraphNet 的节点更新路径实例化。调用方提供与边消息相容的节点特征、拓扑和分区配置。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.node.mesh_node_distributed_block import DistributedMeshNodeBlock

print("onescience.modules.node.mesh_node_distributed_block.DistributedMeshNodeBlock", inspect.signature(DistributedMeshNodeBlock))
print("onescience.modules.node.mesh_node_distributed_block.DistributedMeshNodeBlock.forward", inspect.signature(DistributedMeshNodeBlock.forward))
PY
```

# input_schema

分布式节点更新接收节点特征、与有向图对应的边消息和分区图对象。索引必须匹配相同的本地编号。

# runtime_interfaces

DistributedMeshNodeBlock 由图处理阶段构造，前向消费聚合所需张量并返回更新后的节点特征。

- `modules.node.mesh_node_distributed_block.DistributedMeshNodeBlock` 的调用边界为 `forward(self, efeat: Tensor, nfeat: Tensor, graph: Union[DGLGraph, CuGraphCSC])`。`src/onescience/modules/node/mesh_node_distributed_block.py:10`

# main_functions

按端点索引把边消息规约到节点，再按节点特征执行更新。分区环境由对应图后端维护。

# execution_resources

需要 PyTorch、分布式图依赖及父模型的通信组与分区。资源随边消息数、隐藏宽度和跨分区大小变化。

# operation_limits

用重复入边的小图验证聚合，重排节点时成套更新边索引和分区映射。

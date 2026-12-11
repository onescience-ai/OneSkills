# launch

由分布式 MeshGraphNet 的图处理阶段构造。forward 需要消费端提供一致的边、节点和分区契约，启动前检查 halo 或分布式图对象来源。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.edge.mesh_edge_distributed_block import DistributedMeshEdgeBlock

print("onescience.modules.edge.mesh_edge_distributed_block.DistributedMeshEdgeBlock", inspect.signature(DistributedMeshEdgeBlock))
print("onescience.modules.edge.mesh_edge_distributed_block.DistributedMeshEdgeBlock.forward", inspect.signature(DistributedMeshEdgeBlock.forward))
PY
```

# input_schema

边特征必须按本地边顺序排列，节点特征需覆盖图里用到的两端节点。分布式模式使用对应图分区和跨进程映射。

# runtime_interfaces

DistributedMeshEdgeBlock 由 MeshGraphNet 图阶段建成，按实现前向更新边特征，交给后续节点聚合。

- `modules.edge.mesh_edge_distributed_block.DistributedMeshEdgeBlock` 的调用边界为 `forward(self, efeat: Tensor, nfeat: Tensor, graph: Union[DGLGraph, CuGraphCSC])`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:12`

# main_functions

收集源、目标节点表示并结合边输入执行边级更新。分区通信确保边端点读到正确的节点特征。

# execution_resources

需要 PyTorch、所用图后端及正确初始化的并行环境。边数、跨分区节点及隐藏宽度决定显存和通信量。

# operation_limits

仅凭节点数量不能检查图分片相容性。先验证映射及收发节点顺序，再对照单分区的小图结果。

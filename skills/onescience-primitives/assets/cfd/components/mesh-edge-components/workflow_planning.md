# description

更新图上的边特征，包含适应分布式网格的实现。

# when_to_use

选择 `DistributedMeshEdgeBlock` 所属实现时，需要按任务数据和预期输出核对下列条件。

用小图验证收发索引和边顺序，分布式路径按同样分区对齐通信与索引。

# inputs

边特征、连接关系和图节点表示。

`DistributedMeshEdgeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:90`

# outputs

更新后的边特征，沿用当前图边顺序。

`DistributedMeshEdgeBlock.forward` 的源码返回分支包括 元组 `(efeat_new, nfeat)`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:90`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 用小图验证收发索引和边顺序，分布式路径按同样分区对齐通信与索引。
3. 用可解析的简化场或固定网格任务测试输入输出，再检查边界与内部区域的差异。

# constraints

图分区、边序、节点索引和通信组须保持匹配。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`DistributedMeshEdgeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:90`

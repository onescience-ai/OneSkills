# description

图节点的消息聚合及分布式更新。

# when_to_use

选择 `DistributedMeshNodeBlock` 所属实现时，需要按任务数据和预期输出核对下列条件。

以小图检验边到节点的累积和编号，核对跨分区消息。

# inputs

节点特征、边消息、邻接索引与通信配置。

`DistributedMeshNodeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/node/mesh_node_distributed_block.py:85`

# outputs

聚合并更新后的节点表示。

`DistributedMeshNodeBlock.forward` 的源码返回分支包括 元组 `(efeat, nfeat_new)`。`src/onescience/modules/node/mesh_node_distributed_block.py:85`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 以小图检验边到节点的累积和编号，核对跨分区消息。
3. 用可解析的简化场或固定网格任务测试输入输出，再检查边界与内部区域的差异。

# constraints

必须与发送端边序、节点索引和分区配置对应。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`DistributedMeshNodeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/node/mesh_node_distributed_block.py:85`

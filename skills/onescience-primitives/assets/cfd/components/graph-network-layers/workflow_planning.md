# description

网格和图上的嵌入、图结构与多尺度数据操作。

# when_to_use

选择 `BistrideGraphMessagePassing`, `GraphMessagePassing`, `WeightedEdgeConv`, `partition_graph_with_id_mapping`, `GraphCastEncoderEmbedder` 所属实现时，需要按任务数据和预期输出核对下列条件。

以小图验证索引、排列和消息方向，确认多尺度层级及分区的交接。

# inputs

图拓扑、节点或边特征、多尺度层级及可选分区信息。

`BistrideGraphMessagePassing.forward` 的形参包括 `h`、`m_ids`、`m_gs`、`pos`。`src/onescience/modules/layer/gnn_layers/bsms.py:42`

# outputs

节点、边或图级中间表示。

`BistrideGraphMessagePassing.forward` 的源码返回分支包括 `h`。`src/onescience/modules/layer/gnn_layers/bsms.py:42`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 以小图验证索引、排列和消息方向，确认多尺度层级及分区的交接。
3. 用可解析的简化场或固定网格任务测试输入输出，再检查边界与内部区域的差异。

# constraints

节点和边的置换、batch 索引及区域分区必须一致。

- `DistributedGraph` 构造阶段条件 `self.partition_size != partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.partition_size != self.partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.device != self.device` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`BistrideGraphMessagePassing.forward` 的形参包括 `h`、`m_ids`、`m_gs`、`pos`。`src/onescience/modules/layer/gnn_layers/bsms.py:42`

# description

网格、图、谱与波形辅助工具。

# when_to_use

选择 `partition_graph_with_id_mapping`, `legendreDer`, `phi_`, `get_phi_psi` 所属实现时，需要按任务数据和预期输出核对下列条件。

固定坐标与索引顺序，在小规模可穷举图上比对构建输出。

# inputs

坐标、图拓扑、层级或小波布局数据。

`partition_graph_with_id_mapping` 的形参包括 `global_offsets`、`global_indices`、`mapping_src_ids_to_ranks`、`mapping_dst_ids_to_ranks`、`partition_size`、`partition_rank`、`device`。`src/onescience/modules/utils/distributed_graph.py:133`

# outputs

图索引、网格辅助数据或频域相关结果。

`partition_graph_with_id_mapping` 的源码返回分支包括 `graph_partition`。`src/onescience/modules/utils/distributed_graph.py:133`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 固定坐标与索引顺序，在小规模可穷举图上比对构建输出。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

数据集坐标、索引和变换层级应保持一致。

- `DistributedGraph` 构造阶段条件 `self.partition_size != partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.partition_size != self.partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.device != self.device` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:571`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`partition_graph_with_id_mapping` 的形参包括 `global_offsets`、`global_indices`、`mapping_src_ids_to_ranks`、`mapping_dst_ids_to_ranks`、`partition_size`、`partition_rank`、`device`。`src/onescience/modules/utils/distributed_graph.py:133`

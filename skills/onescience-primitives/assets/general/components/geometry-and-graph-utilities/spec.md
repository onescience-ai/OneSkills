# component_info

网格、图、谱与波形辅助工具。

实现入口包括 `partition_graph_with_id_mapping`, `legendreDer`, `phi_`, `get_phi_psi`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

固定坐标与索引顺序，在小规模可穷举图上比对构建输出。

# input_schema

坐标、图拓扑、层级或小波布局数据。

- `partition_graph_with_id_mapping` 的形参包括 `global_offsets`、`global_indices`、`mapping_src_ids_to_ranks`、`mapping_dst_ids_to_ranks`、`partition_size`、`partition_rank`、`device`。`src/onescience/modules/utils/distributed_graph.py:133`
- `legendreDer` 的形参包括 `k`、`x`。`src/onescience/modules/utils/wavelet_utils.py:7`
- `phi_` 的形参包括 `phi_c`、`x`、`lb`、`ub`。`src/onescience/modules/utils/wavelet_utils.py:16`
- `get_phi_psi` 的形参包括 `k`、`base`。`src/onescience/modules/utils/wavelet_utils.py:21`

# output_schema

图索引、网格辅助数据或频域相关结果。

- `partition_graph_with_id_mapping` 的源码返回分支包括 `graph_partition`。`src/onescience/modules/utils/distributed_graph.py:133`
- `legendreDer` 的源码返回分支包括 `out`。`src/onescience/modules/utils/wavelet_utils.py:7`
- `phi_` 的源码返回分支包括 `np.polynomial.polynomial.Polynomial(phi_c)(x) * (1 - mask)`。`src/onescience/modules/utils/wavelet_utils.py:16`
- `get_phi_psi` 的源码返回分支包括 元组 `(phi, psi1, psi2)`。`src/onescience/modules/utils/wavelet_utils.py:21`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `DistributedGraph` 的构造或函数参数包括 `partition_size`、`graph_partition_group_name=None`、`graph_partition=None`、`global_offsets`、`global_indices`。`src/onescience/modules/utils/distributed_graph.py:571`
- `partition_graph_with_id_mapping` 的构造或函数参数包括 `mapping_src_ids_to_ranks`、`mapping_dst_ids_to_ranks`、`partition_size`、`partition_rank`、`global_offsets`、`global_indices`、`device`。`src/onescience/modules/utils/distributed_graph.py:133`
- `CuGraphCSC` 的构造或函数参数包括 `reverse_graph_bwd=True`、`cache_graph=True`、`partition_size=-1`、`graph_partition=None`、`offsets`、`indices`、`num_src_nodes`、`num_dst_nodes`、`ef_indices=None`。`src/onescience/modules/utils/graph.py:32`
- `legendreDer` 的构造或函数参数包括 `k`、`x`。`src/onescience/modules/utils/wavelet_utils.py:7`
- `phi_` 的构造或函数参数包括 `phi_c`、`x`、`lb=0`、`ub=1`。`src/onescience/modules/utils/wavelet_utils.py:16`
- `get_phi_psi` 的构造或函数参数包括 `k`、`base`。`src/onescience/modules/utils/wavelet_utils.py:21`

# key_dependencies

相关源码可见外部导入 `dgl`、`numpy`、`scipy`、`sympy`、`torch`。

OneScience 内部导入包括 `onescience.distributed`、`onescience.modules.utils`。

# usage_and_risks

数据集坐标、索引和变换层级应保持一致。

- `DistributedGraph` 构造阶段条件 `self.partition_size != partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.partition_size != self.partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.device != self.device` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:571`
- `partition_graph_with_id_mapping` 条件 `num_nodes == 0` 成立时抛出 `RuntimeError`。`src/onescience/modules/utils/distributed_graph.py:133`
- `partition_graph_with_id_mapping` 条件 `graph_partition.sizes[graph_partition.partition_rank][r] != graph_partition.scatter_indices[r].numel()` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/distributed_graph.py:133`
- `CuGraphCSC` 构造阶段条件 `self.ef_indices is not None` 成立时抛出 `AssertionError`。`src/onescience/modules/utils/graph.py:32`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.geometry-and-graph-utilities`。

- `src/onescience/modules/utils/distributed_graph.py`
- `src/onescience/modules/utils/graph.py`
- `src/onescience/modules/utils/wavelet_utils.py`

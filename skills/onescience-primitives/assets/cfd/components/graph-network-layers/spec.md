# component_info

网格和图上的嵌入、图结构与多尺度数据操作。

实现入口包括 `BistrideGraphMessagePassing`, `GraphMessagePassing`, `WeightedEdgeConv`, `partition_graph_with_id_mapping`, `GraphCastEncoderEmbedder`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

以小图验证索引、排列和消息方向，确认多尺度层级及分区的交接。

- `BistrideGraphMessagePassing.forward` 调用的对象成员包括 `down_gmps[i]`、`edge_conv.cal_ew`、`edge_conv`、`bottom_gmp`、`unpools[i]`、`up_gmps[i]`。`src/onescience/modules/layer/gnn_layers/bsms.py:42`
- `GraphMessagePassing.forward` 调用的对象成员包括 `mlp_edge`、`mlp_node`。`src/onescience/modules/layer/gnn_layers/bsms.py:142`
- `GraphCastEncoderEmbedder.forward` 调用的对象成员包括 `grid_node_mlp`、`mesh_node_mlp`、`grid2mesh_edge_mlp`、`mesh_edge_mlp`。`src/onescience/modules/layer/gnn_layers/embedder.py:94`
- `GraphCastDecoderEmbedder.forward` 调用的对象成员包括 `mesh2grid_edge_mlp`。`src/onescience/modules/layer/gnn_layers/embedder.py:156`
- `MeshEdgeBlock.forward` 调用的对象成员包括 `edge_mlp`。`src/onescience/modules/layer/gnn_layers/mesh_edge_block.py:87`
- `MeshGraphMLP.forward` 调用的对象成员包括 `custom_silu_linear_forward`、`default_forward`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:184`
- `MeshGraphEdgeMLPConcat.forward` 调用的对象成员包括 `model`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:250`

# input_schema

图拓扑、节点或边特征、多尺度层级及可选分区信息。

- `BistrideGraphMessagePassing.forward` 的形参包括 `h`、`m_ids`、`m_gs`、`pos`。`src/onescience/modules/layer/gnn_layers/bsms.py:42`
- `GraphMessagePassing.forward` 的形参包括 `x`、`g`、`pos`。`src/onescience/modules/layer/gnn_layers/bsms.py:142`
- `WeightedEdgeConv.forward` 的形参包括 `x`、`g`、`ew`、`aggragating`。`src/onescience/modules/layer/gnn_layers/bsms.py:209`
- `partition_graph_with_id_mapping` 的形参包括 `global_offsets`、`global_indices`、`mapping_src_ids_to_ranks`、`mapping_dst_ids_to_ranks`、`partition_size`、`partition_rank`、`device`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:133`
- `GraphCastEncoderEmbedder.forward` 的形参包括 `grid_nfeat`、`mesh_nfeat`、`g2m_efeat`、`mesh_efeat`。`src/onescience/modules/layer/gnn_layers/embedder.py:94`
- `GraphCastDecoderEmbedder.forward` 的形参包括 `m2g_efeat`。`src/onescience/modules/layer/gnn_layers/embedder.py:156`
- `MeshEdgeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/layer/gnn_layers/mesh_edge_block.py:87`
- `CustomSiLuLinearAutogradFunction.forward` 的形参包括 `ctx`、`features`、`weight`、`bias`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:25`
- `MeshGraphMLP.forward` 的形参包括 `x`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:184`

# output_schema

节点、边或图级中间表示。

- `BistrideGraphMessagePassing.forward` 的源码返回分支包括 `h`。`src/onescience/modules/layer/gnn_layers/bsms.py:42`
- `GraphMessagePassing.forward` 的源码返回分支包括 `self.mlp_node(tmp) + x`。`src/onescience/modules/layer/gnn_layers/bsms.py:142`
- `WeightedEdgeConv.forward` 的源码返回分支包括 `aggr_out`。`src/onescience/modules/layer/gnn_layers/bsms.py:209`
- `partition_graph_with_id_mapping` 的源码返回分支包括 `graph_partition`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:133`
- `GraphCastEncoderEmbedder.forward` 的源码返回分支包括 元组 `(grid_nfeat, mesh_nfeat, g2m_efeat, mesh_efeat)`。`src/onescience/modules/layer/gnn_layers/embedder.py:94`
- `GraphCastDecoderEmbedder.forward` 的源码返回分支包括 `m2g_efeat`。`src/onescience/modules/layer/gnn_layers/embedder.py:156`
- `MeshEdgeBlock.forward` 的源码返回分支包括 元组 `(efeat_new, nfeat)`。`src/onescience/modules/layer/gnn_layers/mesh_edge_block.py:87`
- `CustomSiLuLinearAutogradFunction.forward` 的源码返回分支包括 `out`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:25`
- `MeshGraphMLP.forward` 的源码返回分支包括 `self.custom_silu_linear_forward(x)`、`self.default_forward(x)`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:184`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `BistrideGraphMessagePassing` 的构造或函数参数包括 `unet_depth`、`latent_dim`、`hidden_layer`、`pos_dim`。`src/onescience/modules/layer/gnn_layers/bsms.py:9`
- `GraphMessagePassing` 的构造或函数参数包括 `latent_dim`、`hidden_layer`、`pos_dim`。`src/onescience/modules/layer/gnn_layers/bsms.py:116`
- `DistributedGraph` 的构造或函数参数包括 `partition_size`、`graph_partition_group_name=None`、`graph_partition=None`、`global_offsets`、`global_indices`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`
- `partition_graph_with_id_mapping` 的构造或函数参数包括 `mapping_src_ids_to_ranks`、`mapping_dst_ids_to_ranks`、`partition_size`、`partition_rank`、`global_offsets`、`global_indices`、`device`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:133`
- `GraphCastEncoderEmbedder` 的构造或函数参数包括 `input_dim_grid_nodes=474`、`input_dim_mesh_nodes=3`、`input_dim_edges=4`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`。`src/onescience/modules/layer/gnn_layers/embedder.py:9`
- `GraphCastDecoderEmbedder` 的构造或函数参数包括 `input_dim_edges=4`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`。`src/onescience/modules/layer/gnn_layers/embedder.py:110`
- `CuGraphCSC` 的构造或函数参数包括 `reverse_graph_bwd=True`、`cache_graph=True`、`partition_size=-1`、`graph_partition=None`、`offsets`、`indices`、`num_src_nodes`、`num_dst_nodes`、`ef_indices=None`。`src/onescience/modules/layer/gnn_layers/graph.py:32`
- `MeshEdgeBlock` 的构造或函数参数包括 `input_dim_nodes=512`、`input_dim_edges=512`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`、`do_concat_trick=False`。`src/onescience/modules/layer/gnn_layers/mesh_edge_block.py:12`
- `MeshGraphMLP` 的构造或函数参数包括 `input_dim`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:86`
- `MeshGraphEdgeMLPConcat` 的构造或函数参数包括 `efeat_dim=512`、`src_dim=512`、`dst_dim=512`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=2`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:190`

# key_dependencies

相关源码可见外部导入 `dgl`、`torch`。

OneScience 内部导入包括 `onescience.distributed`、`onescience.models.gnn_layers`。

# usage_and_risks

节点和边的置换、batch 索引及区域分区必须一致。

- `DistributedGraph` 构造阶段条件 `self.partition_size != partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.partition_size != self.partition_size` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`
- `DistributedGraph` 构造阶段条件 `graph_partition.device != self.device` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:571`
- `partition_graph_with_id_mapping` 条件 `num_nodes == 0` 成立时抛出 `RuntimeError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:133`
- `partition_graph_with_id_mapping` 条件 `graph_partition.sizes[graph_partition.partition_rank][r] != graph_partition.scatter_indices[r].numel()` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/distributed_graph.py:133`
- `CuGraphCSC` 构造阶段条件 `self.ef_indices is not None` 成立时抛出 `AssertionError`。`src/onescience/modules/layer/gnn_layers/graph.py:32`
- `MeshGraphMLP` 构造阶段条件 `norm_type not in ['LayerNorm', 'TELayerNorm']` 成立时抛出 `ValueError`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:86`
- `MeshGraphMLP` 构造阶段条件 `norm_type == 'TELayerNorm' and (not te_imported)` 成立时抛出 `ValueError`。`src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py:86`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.graph-network-layers`。

- `src/onescience/modules/layer/gnn_layers/bsms.py`
- `src/onescience/modules/layer/gnn_layers/distributed_graph.py`
- `src/onescience/modules/layer/gnn_layers/embedder.py`
- `src/onescience/modules/layer/gnn_layers/graph.py`
- `src/onescience/modules/layer/gnn_layers/mesh_edge_block.py`
- `src/onescience/modules/layer/gnn_layers/mesh_graph_mlp.py`
- `src/onescience/modules/layer/gnn_layers/mesh_node_block.py`
- `src/onescience/modules/layer/gnn_layers/utils.py`

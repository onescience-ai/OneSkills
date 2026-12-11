# architecture_overview

先把高维网格表示压缩至潜在表示，再用独立的序列模块做时序演化。

`Mesh_Reduced` 的成员中，`encoder_processor` 对应 `MeshGraphNet`、`decoder_processor` 对应 `MeshGraphNet`。`src/onescience/models/mesh_reduced/mesh_reduced.py:8`

# parameter_scale

粗网格节点数决定压缩表征的空间规模，序列模块另配置潜在宽度和历史布局。

- `Mesh_Reduced` 的构造或函数参数包括 `input_dim_nodes`、`input_dim_edges`、`output_decode_dim`、`output_encode_dim=3`、`processor_size=15`、`num_layers_node_processor=2`、`num_layers_edge_processor=2`、`hidden_dim_processor=128`、`hidden_dim_node_encoder=128`。`src/onescience/models/mesh_reduced/mesh_reduced.py:8`
- `Sequence_Model` 的构造或函数参数包括 `input_dim`、`input_context_dim`、`dropout_rate=0.0`、`num_layers_decoder=3`、`num_heads=8`、`dim_feedforward_scale=4`、`num_layers_context_encoder=2`、`num_layers_input_encoder=2`、`num_layers_output_encoder=2`。`src/onescience/models/mesh_reduced/temporal_model.py:12`

# architecture_structure

Mesh_Reduced 提供压缩与恢复方法，Sequence_Model 负责潜在序列推进。

- `Mesh_Reduced` 的构造成员包括 `encoder_processor`（`MeshGraphNet`）、`decoder_processor`（`MeshGraphNet`）。`src/onescience/models/mesh_reduced/mesh_reduced.py:8`
- `Sequence_Model` 的构造成员包括 `decoder`（`TransformerDecoder`）、`input_encoder`（`MeshGraphMLP`）、`output_encoder`（`MeshGraphMLP`）、`context_encoder`（`MeshGraphMLP`）。`src/onescience/models/mesh_reduced/temporal_model.py:12`

# input_schema

待压缩网格、跨网格映射输入及序列模块的潜在历史。

- `Mesh_Reduced.encode` 的形参包括 `x`、`edge_features`、`graph`、`position_mesh`、`position_pivotal`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`
- `Mesh_Reduced.decode` 的形参包括 `x`、`edge_features`、`graph`、`position_mesh`、`position_pivotal`。`src/onescience/models/mesh_reduced/mesh_reduced.py:164`
- `Sequence_Model.forward` 的形参包括 `x`、`context`。`src/onescience/models/mesh_reduced/temporal_model.py:101`
- `Sequence_Model.sample` 的形参包括 `z0`、`step_size`、`context`。`src/onescience/models/mesh_reduced/temporal_model.py:116`

# output_schema

压缩结果与索引、权重，或经解码恢复的网格场。

- `Mesh_Reduced.encode` 的源码返回分支包括 `x`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`
- `Mesh_Reduced.decode` 的源码返回分支包括 `x`。`src/onescience/models/mesh_reduced/mesh_reduced.py:164`
- `Sequence_Model.forward` 的源码返回分支包括 `output[:, 1:]`。`src/onescience/models/mesh_reduced/temporal_model.py:101`
- `Sequence_Model.sample` 的源码返回分支包括 `z`。`src/onescience/models/mesh_reduced/temporal_model.py:116`

# shape_transformations

压缩路径返回潜在特征、节点索引及插值权重，恢复路径依赖同一映射。

- `Mesh_Reduced.encode` 中 `batch_mesh` 取 `nodes_index.repeat_interleave(graph.batch_num_nodes())`，`position_mesh_batch` 取 `position_mesh.repeat(graph.batch_size, 1)`，`position_pivotal_batch` 取 `position_pivotal.repeat(graph.batch_size, 1)`，`batch_pivotal` 取 `nodes_index.repeat_interleave(torch.tensor([len(position_pivotal)] * graph.batch_size).to(x.device))`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`
- `Mesh_Reduced.decode` 中 `batch_mesh` 取 `nodes_index.repeat_interleave(graph.batch_num_nodes())`，`position_mesh_batch` 取 `position_mesh.repeat(graph.batch_size, 1)`，`position_pivotal_batch` 取 `position_pivotal.repeat(graph.batch_size, 1)`，`batch_pivotal` 取 `nodes_index.repeat_interleave(torch.tensor([len(position_pivotal)] * graph.batch_size).to(x.device))`。`src/onescience/models/mesh_reduced/mesh_reduced.py:164`
- `Sequence_Model.forward` 中 `x` 取 `torch.cat([context, x], dim=1)`。`src/onescience/models/mesh_reduced/temporal_model.py:101`
- `Sequence_Model.sample` 中 `prediction` 取 `self.forward(z, context)[:, -1].unsqueeze(1)`。`src/onescience/models/mesh_reduced/temporal_model.py:116`

# key_dependencies

相关源码可见外部导入 `torch`、`torch_cluster`、`torch_scatter`。

OneScience 内部导入包括 `onescience.models.gnn_layers`、`onescience.models.layers`、`onescience.models.meshgraphnet`。

# common_modification_points

更改粗网格后重新计算映射和权重，并确认时序模型输入宽度及历史序列布局。

- `Mesh_Reduced.encode` 调用的对象成员包括 `encoder_processor`、`PivotalNorm`、`knn_interpolate`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`
- `Mesh_Reduced.decode` 调用的对象成员包括 `knn_interpolate`、`decoder_processor`。`src/onescience/models/mesh_reduced/mesh_reduced.py:164`
- `Sequence_Model.forward` 调用的对象成员包括 `context_encoder`、`input_encoder`、`generate_square_subsequent_mask`、`decoder`、`output_encoder`。`src/onescience/models/mesh_reduced/temporal_model.py:101`

# implementation_risks

保留原始网格到压缩网格的映射。用相同采样设置区分重建误差和时间推进误差。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.mesh-reduced`。

- `src/onescience/models/mesh_reduced/mesh_reduced.py`
- `src/onescience/models/mesh_reduced/temporal_model.py`

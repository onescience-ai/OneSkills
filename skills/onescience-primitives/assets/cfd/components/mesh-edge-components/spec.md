# component_info

更新图上的边特征，包含适应分布式网格的实现。

实现入口包括 `DistributedMeshEdgeBlock`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

用小图验证收发索引和边顺序，分布式路径按同样分区对齐通信与索引。

- `DistributedMeshEdgeBlock.forward` 调用的对象成员包括 `edge_mlp`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:90`

# input_schema

边特征、连接关系和图节点表示。

- `DistributedMeshEdgeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:90`

# output_schema

更新后的边特征，沿用当前图边顺序。

- `DistributedMeshEdgeBlock.forward` 的源码返回分支包括 元组 `(efeat_new, nfeat)`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:90`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `DistributedMeshEdgeBlock` 的构造或函数参数包括 `input_dim_nodes=512`、`input_dim_edges=512`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`、`do_concat_trick=False`。`src/onescience/modules/edge/mesh_edge_distributed_block.py:12`

# key_dependencies

相关源码可见外部导入 `dgl`、`torch`。

OneScience 内部导入包括 `onescience.modules.mlp`、`onescience.modules.utils`。

# usage_and_risks

图分区、边序、节点索引和通信组须保持匹配。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.mesh-edge-components`。

- `src/onescience/modules/edge/mesh_edge_distributed_block.py`

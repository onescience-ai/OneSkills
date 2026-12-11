# component_info

图节点的消息聚合及分布式更新。

实现入口包括 `DistributedMeshNodeBlock`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

以小图检验边到节点的累积和编号，核对跨分区消息。

- `DistributedMeshNodeBlock.forward` 调用的对象成员包括 `node_mlp`。`src/onescience/modules/node/mesh_node_distributed_block.py:85`

# input_schema

节点特征、边消息、邻接索引与通信配置。

- `DistributedMeshNodeBlock.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/node/mesh_node_distributed_block.py:85`

# output_schema

聚合并更新后的节点表示。

- `DistributedMeshNodeBlock.forward` 的源码返回分支包括 元组 `(efeat, nfeat_new)`。`src/onescience/modules/node/mesh_node_distributed_block.py:85`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `DistributedMeshNodeBlock` 的构造或函数参数包括 `input_dim_nodes=512`、`input_dim_edges=512`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`、`aggregation='sum'`。`src/onescience/modules/node/mesh_node_distributed_block.py:10`

# key_dependencies

相关源码可见外部导入 `dgl`、`torch`。

OneScience 内部导入包括 `onescience.modules.mlp`、`onescience.modules.utils`。

# usage_and_risks

必须与发送端边序、节点索引和分区配置对应。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.mesh-node-components`。

- `src/onescience/modules/node/mesh_node_distributed_block.py`

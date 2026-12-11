# architecture_overview

SE(3) Transformer 根据图上相对几何更新分阶张量特征，提供节点版与图池化版。

`SE3Transformer` 的成员中，`graph_modules` 对应 `Sequential`、`pooling_module` 对应 `GPooling`。`src/onescience/models/se3_transformer/transformer.py:62`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `SE3Transformer` 的构造或函数参数包括 `num_layers`、`num_heads`、`channels_div`、`pooling=None`、`norm=True`、`use_layer_norm=True`、`fiber_in`、`fiber_hidden`、`fiber_out`。`src/onescience/models/se3_transformer/transformer.py:62`
- `SE3TransformerPooled` 的构造或函数参数包括 `num_channels`、`output_dim`、`fiber_in`、`fiber_out`、`fiber_edge`、`num_degrees`。`src/onescience/models/se3_transformer/transformer.py:182`
- `Fiber` 的构造或函数参数包括 `structure`。`src/onescience/models/se3_transformer/fiber.py:37`

# architecture_structure

以图的相对边几何计算等变注意力或相关基函数，再按 fiber 汇总。

- `SE3Transformer` 的构造成员包括 `graph_modules`（`Sequential`）、`pooling_module`（`GPooling`）。`src/onescience/models/se3_transformer/transformer.py:62`
- `SE3TransformerPooled` 的构造成员包括 `transformer`（`SE3Transformer`）、`mlp`（`nn.Sequential`）。`src/onescience/models/se3_transformer/transformer.py:182`

# input_schema

图及各阶特征、边几何，按所用接口提供基函数或相关构图输入。

- `SE3Transformer.forward` 的形参包括 `graph`、`node_feats`、`edge_feats`、`basis`。`src/onescience/models/se3_transformer/transformer.py:136`
- `SE3TransformerPooled.forward` 的形参包括 `graph`、`node_feats`、`edge_feats`、`basis`。`src/onescience/models/se3_transformer/transformer.py:209`

# output_schema

按 fiber 分阶输出节点特征，池化版返回图级表征。

- `SE3Transformer.forward` 的源码返回分支包括 `self.pooling_module(node_feats, graph=graph)`、`node_feats[str(self.return_type)]`、`node_feats`。`src/onescience/models/se3_transformer/transformer.py:136`
- `SE3TransformerPooled.forward` 的源码返回分支包括 `y`。`src/onescience/models/se3_transformer/transformer.py:209`

# shape_transformations

节点特征按分阶字典组织，池化版本将节点表示汇总为图级结果。

- `SE3TransformerPooled.forward` 中 `feats` 取 `self.transformer(graph, node_feats, edge_feats, basis).squeeze(-1)`，`y` 取 `self.mlp(feats).squeeze(-1)`。`src/onescience/models/se3_transformer/transformer.py:209`

# key_dependencies

相关源码可见外部导入 `dgl`、`torch`。

OneScience 内部导入包括 `onescience.models.se3_transformer`、`onescience.utils.se3_transformer`。

# common_modification_points

调整 fiber 组成时同步核对注意力、层间通道和输出池化结构。

- `SE3Transformer.forward` 调用的对象成员包括 `graph_modules`、`pooling_module`。`src/onescience/models/se3_transformer/transformer.py:136`
- `SE3TransformerPooled.forward` 调用的对象成员包括 `transformer`、`mlp`。`src/onescience/models/se3_transformer/transformer.py:209`

# implementation_risks

Fibers 描述各阶特征通道。几何、基函数、边序与节点索引应对齐。

- `SE3Transformer` 构造阶段断言 `return_type is not None`。`src/onescience/models/se3_transformer/transformer.py:62`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.models.se3-transformer`。

- `src/onescience/models/se3_transformer/transformer.py`
- `src/onescience/models/se3_transformer/fiber.py`

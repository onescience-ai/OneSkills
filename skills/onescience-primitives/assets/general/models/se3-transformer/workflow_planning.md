# description

SE(3) Transformer 根据图上相对几何更新分阶张量特征，提供节点版与图池化版。

# when_to_use

需要在图上同时处理不同变换阶数的特征。图级读出选择 pooled 版本。

# inputs

图及各阶特征、边几何，按所用接口提供基函数或相关构图输入。

`SE3Transformer.forward` 的形参包括 `graph`、`node_feats`、`edge_feats`、`basis`。`src/onescience/models/se3_transformer/transformer.py:136`

# outputs

按 fiber 分阶输出节点特征，池化版返回图级表征。

`SE3Transformer.forward` 的源码返回分支包括 `self.pooling_module(node_feats, graph=graph)`、`node_feats[str(self.return_type)]`、`node_feats`。`src/onescience/models/se3_transformer/transformer.py:136`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 用同一图比较不同坐标变换下的输出，对齐各阶通道数及边序。
3. 使用同一图及其刚体变换对照节点或图级输出，检查各阶宽度、边序和旋转约定。

# constraints

Fibers 描述各阶特征通道。几何、基函数、边序与节点索引应对齐。

- `SE3Transformer` 构造阶段断言 `return_type is not None`。`src/onescience/models/se3_transformer/transformer.py:62`

# next_phase_recommendation

调整 fiber 组成时同步核对注意力、层间通道和输出池化结构。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`SE3Transformer.forward` 的形参包括 `graph`、`node_feats`、`edge_feats`、`basis`。`src/onescience/models/se3_transformer/transformer.py:136`

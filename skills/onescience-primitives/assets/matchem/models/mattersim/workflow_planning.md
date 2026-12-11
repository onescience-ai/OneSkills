# description

MatterSim 用 M3Gnet 从周期原子图预测势能相关量，并提供势函数封装。

# when_to_use

需要从周期原子图估计势能或封装中定义的派生输出时使用。模型类型和权重遵守同一构图协议。

# inputs

包含物种、位置和邻接相关字段的周期原子图。

`M3Gnet.forward` `input` 中直接读取 `atom_pos`、`cell`、`pbc_offsets`、`atom_attr`、`edge_index`、`three_body_indices`、`num_bonds`、`num_triple_ij`、`num_atoms`、`num_graphs`、`batch`、`num_three_body`。`src/onescience/models/mattersim/mattersim.py:71`

# outputs

原子图势能以及封装接口请求的派生性质。

`M3Gnet.forward` 的源码返回分支包括 `energies`。`src/onescience/models/mattersim/mattersim.py:71`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 确认加载的配置与图转换器一致，分别校验能量、力和应力形状与单位。
3. 用单结构和批量结构核对能量规约及原子级力顺序，周期样本检查胞偏移和量纲。

# constraints

保持原子图转换、元素表、截断和单位与权重一致。分别核对能量、力与应力是否可用。

# next_phase_recommendation

更换图构建或元素表需要对照权重输入。检查预测的应力和力是否来自所选封装入口。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`M3Gnet.forward` `input` 中直接读取 `atom_pos`、`cell`、`pbc_offsets`、`atom_attr`、`edge_index`、`three_body_indices`、`num_bonds`、`num_triple_ij`、`num_atoms`、`num_graphs`、`batch`、`num_three_body`。`src/onescience/models/mattersim/mattersim.py:71`

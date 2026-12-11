# description

先把高维网格表示压缩至潜在表示，再用独立的序列模块做时序演化。

# when_to_use

高维 CFD 网格可以使用固定的粗层节点和映射时适用；时序预测在这个潜空间内完成。

# inputs

待压缩网格、跨网格映射输入及序列模块的潜在历史。

`Mesh_Reduced.encode` 的形参包括 `x`、`edge_features`、`graph`、`position_mesh`、`position_pivotal`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`

# outputs

压缩结果与索引、权重，或经解码恢复的网格场。

`Mesh_Reduced.encode` 的源码返回分支包括 `x`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 先检查压缩与恢复的映射误差，再用固定潜在采样比较时序预测和原网格误差。
3. 先对比原场与压缩后立即恢复的场，再以相同映射检查预测恢复的误差。

# constraints

保留原始网格到压缩网格的映射。用相同采样设置区分重建误差和时间推进误差。

# next_phase_recommendation

更改粗网格后重新计算映射和权重，并确认时序模型输入宽度及历史序列布局。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`Mesh_Reduced.encode` 的形参包括 `x`、`edge_features`、`graph`、`position_mesh`、`position_pivotal`。`src/onescience/models/mesh_reduced/mesh_reduced.py:143`

# description

MatRIS 的图构造、径向与交互层、预测头，以及可选融合算子。

# when_to_use

选择 `AtomTypeEmbedding`, `EdgeBasisEmbedding`, `ThreebodyEmbedding`, `FusedSiLU`, `FusedSigmoid` 所属实现时，需要按任务数据和预期输出核对下列条件。

用相同图输入比较基础与融合算子，再核对输出单位和数值精度。

# inputs

物种、坐标和邻域图，按实现提供径向特征或扩展后端参数。

`AtomTypeEmbedding.forward` 的形参包括 `atom_type`。`src/onescience/modules/embedding/matris_embedding.py:31`

# outputs

图、物理中间量、预测头结果或等价融合结果。

`AtomTypeEmbedding.forward` 的源码返回分支包括 `node_feat`。`src/onescience/modules/embedding/matris_embedding.py:31`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 用相同图输入比较基础与融合算子，再核对输出单位和数值精度。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

分别核对图索引、元素表和扩展后端，比较融合与基本实现时保持数据一致。

- `ForceStressHead.forward` 断言 `total_energy is not None`。`src/onescience/modules/head/matris_head.py:193`
- `ForceStressHead.forward` 断言 `node_feat is not None`。`src/onescience/modules/head/matris_head.py:193`
- `ForceStressHead.forward` 断言 `edge_feat is not None`。`src/onescience/modules/head/matris_head.py:193`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`AtomTypeEmbedding.forward` 的形参包括 `atom_type`。`src/onescience/modules/embedding/matris_embedding.py:31`

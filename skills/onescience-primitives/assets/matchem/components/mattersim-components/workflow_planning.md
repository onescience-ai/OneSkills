# description

MatterSim 使用图嵌入、径向与角向层、图交互以及效应缩放。

# when_to_use

选择 `ThreeDInteraction`, `AtomLayer`, `EdgeLayer`, `e3nn_basias`, `BesselBasis` 所属实现时，需要按任务数据和预期输出核对下列条件。

依次核对物种外推、图索引与缩放参数，使用同一配置比较图级结果。

# inputs

周期邻域图、原子或边特征和径向角向信息。

`ThreeDInteraction.forward` 的形参包括 `edge_attr`、`three_basis`、`atom_attr`、`edge_index`、`three_body_index`、`edge_length`、`num_edges`、`num_triple_ij`、`total_num_bonds`、`three_body_edge_map`。`src/onescience/modules/block/mattersim_block.py:58`

# outputs

嵌入、交互更新、标准化或回归结果。

`ThreeDInteraction.forward` 的源码返回分支包括 `edge_attr_prime`。`src/onescience/modules/block/mattersim_block.py:58`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 依次核对物种外推、图索引与缩放参数，使用同一配置比较图级结果。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

验证原子图约定、权重内部标准化和输出单位。

- `compile_mode` 条件 `mode not in _VALID_MODES` 成立时抛出 `ValueError`。`src/onescience/modules/func_utils/mattersim_jit.py:25`
- `get_compile_mode` 断言 `mode in _VALID_MODES`。`src/onescience/modules/func_utils/mattersim_jit.py:48`
- `compile` 条件 `mode == 'unsupported'` 成立时抛出 `NotImplementedError`。`src/onescience/modules/func_utils/mattersim_jit.py:70`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`ThreeDInteraction.forward` 的形参包括 `edge_attr`、`three_basis`、`atom_attr`、`edge_index`、`three_body_index`、`edge_length`、`num_edges`、`num_triple_ij`、`total_num_bonds`、`three_body_edge_map`。`src/onescience/modules/block/mattersim_block.py:58`

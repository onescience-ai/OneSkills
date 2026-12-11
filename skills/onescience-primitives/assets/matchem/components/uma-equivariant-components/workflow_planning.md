# description

UMA 的 SO(2) 和 SO(3) 等变层、旋转、采样和原子图辅助组件。

# when_to_use

选择 `MOLEDGL`, `interval_intersection`, `Act`, `Sine`, `SIREN` 所属实现时，需要按任务数据和预期输出核对下列条件。

保持 SO(2) 或 SO(3) 约定、邻域和专家路由对应，先核对无缓存模式的数值。

# inputs

等变表征、邻域图或旋转基，部分分支接收专家或 GPU 图配置。

`MOLEDGL.forward` 的形参包括 `x`。`src/onescience/modules/block/uma_mole_block.py:99`

# outputs

旋转后的特征、图关系或分阶消息。

`MOLEDGL.forward` 的源码返回分支包括 `r`。`src/onescience/modules/block/uma_mole_block.py:99`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 保持 SO(2) 或 SO(3) 约定、邻域和专家路由对应，先核对无缓存模式的数值。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

按分支核对角动量、旋转基、专家路由、GPU 图缓存边界和元素配置。

- `MOLEDGL` 构造阶段断言 `global_mole_tensors is not None`。`src/onescience/modules/block/uma_mole_block.py:77`
- `cg_change_mat` 条件 `ang_mom not in [2]` 成立时抛出 `NotImplementedError`。`src/onescience/modules/func_utils/uma_irreps.py:8`
- `init_edge_rot_mat` 断言 `torch.max(vec_dot) < 0.99`。`src/onescience/modules/func_utils/uma_rotation.py:14`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`MOLEDGL.forward` 的形参包括 `x`。`src/onescience/modules/block/uma_mole_block.py:99`

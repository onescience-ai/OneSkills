# description

晶体去噪器的基展开、径向嵌入和原子特征交互层。

# when_to_use

选择 `AtomUpdateBlock`, `OutputBlock`, `Dense`, `ScaledSiLU`, `SiQU` 所属实现时，需要按任务数据和预期输出核对下列条件。

先确认晶胞、周期偏移和径向截断，再检查同一结构的周期等价表示。

# inputs

周期原子图、相对位移和所需径向或角向特征。

`AtomUpdateBlock.forward` 的形参包括 `h`、`m`、`rbf`、`id_j`。`src/onescience/modules/layer/mattergen/atom_update_block.py:63`

# outputs

原子、边或邻域消息的中间表征。

`AtomUpdateBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/mattergen/atom_update_block.py:63`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先确认晶胞、周期偏移和径向截断，再检查同一结构的周期等价表示。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

保持周期偏移、晶胞和特征截断与模型匹配。

- `OutputBlock` 构造阶段断言 `isinstance(output_init, str)`。`src/onescience/modules/layer/mattergen/atom_update_block.py:87`
- `PolynomialEnvelope` 构造阶段断言 `exponent > 0`。`src/onescience/modules/layer/mattergen/radial_basis.py:16`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`AtomUpdateBlock.forward` 的形参包括 `h`、`m`、`rbf`、`id_j`。`src/onescience/modules/layer/mattergen/atom_update_block.py:63`

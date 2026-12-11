# description

TACE 提供 Cartesian 张量和 e3nn 两条等变势函数实现，并有统一 TensorModel 接口。

# when_to_use

选择和权重匹配的 Cartesian 或 e3nn 表示后端。实际物理输出由图和 readout 配置决定。

# inputs

原子图及 data 字典，依表示后端和物理项配置提供相应几何。

`cartTACE.forward` 的形参包括 `data`、`graph`。`src/onescience/models/tace/architectures/cartesian.py:665`

# outputs

由目标属性及读出配置决定的字典。

`cartTACE.forward` 的源码返回分支包括 `self.readout_fn(data, graph, rep) | rep`。`src/onescience/models/tace/architectures/cartesian.py:665`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先匹配 Cartesian 或 e3nn 表示和权重，再核对基本性质与显式长程项的数值结果。
3. 以小结构对照能量输出和所选导数。验证可选长程或自洽项时保存相应开关并单独做物理对照。

# constraints

表示基、角动量截断、物种映射与权重必须一致。采用显式长程或自洽项时单独验证相应性质。

- `cartTACE` 构造阶段条件 `'energy' not in self.target_property` 成立时抛出 `ValueError`。`src/onescience/models/tace/architectures/cartesian.py:27`
- `cartTACE` 构造阶段断言 `self.use_alllayer == False`。`src/onescience/models/tace/architectures/cartesian.py:27`
- `e3nnTACE` 构造阶段条件 `'energy' not in self.target_property` 成立时抛出 `ValueError`。`src/onescience/models/tace/architectures/e3nn.py:28`

# next_phase_recommendation

变更阶数和目标属性前同步核对表示配置和读出。当前两模型构造器均要求目标属性含 energy。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`cartTACE.forward` 的形参包括 `data`、`graph`。`src/onescience/models/tace/architectures/cartesian.py:665`

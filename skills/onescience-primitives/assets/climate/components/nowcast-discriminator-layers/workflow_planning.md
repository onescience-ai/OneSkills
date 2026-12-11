# description

临近预报的空间判别和谱归一化层。

# when_to_use

选择 `LBlockDown`, `DBlock2D_1`, `DBlock3D_1`, `SpaDiscriminator`, `SpectralNorm` 所属实现时，需要按任务数据和预期输出核对下列条件。

对齐真实与预测场的形状和预处理，检查判别分支与生成分支的数据契约。

# inputs

临近预报的空间观测或预测张量，使用一致网格布局。

`LBlockDown.forward` 的形参包括 `x`。`src/onescience/modules/layer/discrimination/DBlock2.py:11`

# outputs

判别得分或面向判别网络的中间特征。

`LBlockDown.forward` 的源码返回分支包括 `out`。`src/onescience/modules/layer/discrimination/DBlock2.py:11`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 对齐真实与预测场的形状和预处理，检查判别分支与生成分支的数据契约。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

按照训练预处理提供空间布局，维持真实与预测样本相同的变量组织。

- `depth_to_space` 条件 `ch % (scale_factor * scale_factor) != 0` 成立时抛出 `ValueError`。`src/onescience/modules/layer/discrimination/utils.py:4`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`LBlockDown.forward` 的形参包括 `x`。`src/onescience/modules/layer/discrimination/DBlock2.py:11`

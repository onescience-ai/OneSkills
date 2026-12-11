# description

Pangu 的混合变量维和气压层网格组件以及分布式融合。

# when_to_use

选择 `DistributedMlp`, `Mlp`, `DropPath`, `PanguDistributedFuser`, `DropPath` 所属实现时，需要按任务数据和预期输出核对下列条件。

按模型的压力层与变量布局检查窗口和阶段交接。

# inputs

地表和高空 token、压力层布局及阶段配置。

`DistributedMlp.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:47`

# outputs

窗口融合、采样或分布式气象中间表示。

`DistributedMlp.forward` 的源码返回分支包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:47`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 按模型的压力层与变量布局检查窗口和阶段交接。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

逐层核对 pressure level 组织、窗口和分区布局。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`DistributedMlp.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:47`

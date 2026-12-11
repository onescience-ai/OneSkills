# description

从模型表征恢复物理场，或施加守恒恢复修正。

# when_to_use

选择 `GlobalMeanCorrector`, `OneRecovery` 所属实现时，需要按任务数据和预期输出核对下列条件。

核对 patch 重排及面积度量，守恒分支用合适的积分量验证。

# inputs

需要恢复的网格 token 或带约束的物理场。

`GlobalMeanCorrector.forward` 的形参包括 `field`、`target_mean`、`weights`。`src/onescience/modules/recovery/conservation.py:30`

# outputs

恢复到原空间布局或经守恒修正的场。

`GlobalMeanCorrector.forward` 的源码返回分支包括 `values + target - current`、`torch.where(current > 0, values * (target / denominator), target.expand_as(values))`。`src/onescience/modules/recovery/conservation.py:30`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 核对 patch 重排及面积度量，守恒分支用合适的积分量验证。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

恢复布局、单位、守恒量及边界应来自同一数据契约。

- `GlobalMeanCorrector.forward` 条件 `field.ndim < 2 or min(field.shape) < 1 or (not field.is_floating_point()) or (not torch.isfinite(field).all())` 成立时抛出 `ValueError`。`src/onescience/modules/recovery/conservation.py:30`
- `GlobalMeanCorrector.forward` 条件 `not torch.isfinite(target).all() or (self.nonnegative and (target < 0).any())` 成立时抛出 `ValueError`。`src/onescience/modules/recovery/conservation.py:30`
- `GlobalMeanCorrector.forward` 条件 `not torch.isfinite(weights).all() or (weights < 0).any()` 成立时抛出 `ValueError`。`src/onescience/modules/recovery/conservation.py:30`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`GlobalMeanCorrector.forward` 的形参包括 `field`、`target_mean`、`weights`。`src/onescience/modules/recovery/conservation.py:30`

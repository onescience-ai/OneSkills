# description

AFNO 频域混合算子与 style 分发。

# when_to_use

选择 `OneAFNO` 所属实现时，需要按任务数据和预期输出核对下列条件。

核对位置和通道布局，再检查保留模态、分块可整除性及网格恢复。

# inputs

规则网格或 patch token，按 AFNO 风格传入频域分块参数。

`OneAFNO.forward` 的形参包括 `x`。`src/onescience/modules/afno/oneafno.py:27`

# outputs

频域混合后的特征，叠加到原模型的空间表示。

`OneAFNO.forward` 的源码返回分支包括 `self.afno(x)`。`src/onescience/modules/afno/oneafno.py:27`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 核对位置和通道布局，再检查保留模态、分块可整除性及网格恢复。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

窗口、通道块和频带设置必须与 patch 特征布局吻合。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`OneAFNO.forward` 的形参包括 `x`。`src/onescience/modules/afno/oneafno.py:27`

# description

OceanCast 在 patch 网格上进行特征建模，再把预测重排为 (B,C_out,H,W) 海洋场。

# when_to_use

有固定经纬度海洋变量及海陆掩码时使用，应保证变量和层次与模型训练输入一致。

# inputs

按模型 img_size、patch_size 与变量通道组织的二维海洋场。

`OceanCast.forward` 的形参包括 `x`。`src/onescience/models/oceancast/oceancast.py:74`

# outputs

恢复为 (B,C_out,H,W) 的海洋场。

`OceanCast.forward` 的源码返回分支包括 `x`。`src/onescience/models/oceancast/oceancast.py:74`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 从配套数据确定掩码与变量层次，检查网格和变量顺序，再报告有效海域误差。
3. 检查 patch 展开后的 H、W 和变量通道。仅用共同有效海域统计，分开报告各变量指标。

# constraints

经纬网格、变量、深度层与海陆掩膜必须和训练数据一致。误差统计只在有物理意义的有效区域计算。

# next_phase_recommendation

改变网格尺寸涉及位置表示、网格 patch 和恢复头。变更变量或深度层时保持输入输出通道配套。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`OceanCast.forward` 的形参包括 `x`。`src/onescience/models/oceancast/oceancast.py:74`

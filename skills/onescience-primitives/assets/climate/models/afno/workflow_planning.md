# description

把规则网格切成 patch，在频域按通道块做自适应混合，然后恢复格点。PrecipNet 将 AFNO 骨干的输出接入降水头。

# when_to_use

网格满足固定图片尺寸和 patch 约束时使用 AFNONet。预测目标是降水时单独检查 PrecipNet 的骨干和输出头。

# inputs

符合构造网格、patch 尺寸和输入通道的二维场。

`PrecipNet.forward` 的形参包括 `x`。`src/onescience/models/afno/afnonet.py:164`

# outputs

AFNONet 恢复二维输出场，PrecipNet 输出降水分支结果。

`PrecipNet.forward` 的源码返回分支包括 `x`。`src/onescience/models/afno/afnonet.py:164`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 按空间分辨率和通道数选择 patch 及频谱分块，再校验输出格点与目标对齐。
3. 对固定分辨率验证输入通道、patch 展开和结果布局。使用单频或平滑场时检查被截掉的高频成分。

# constraints

初始化时固定网格尺寸、patch 大小和输入输出通道。FourCastNet 的模型卡单独规定天气变量和预处理。

# next_phase_recommendation

更改网格优先同步构造尺寸、patch 除数和位置表。更改输出变量时重配恢复头。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`PrecipNet.forward` 的形参包括 `x`。`src/onescience/models/afno/afnonet.py:164`

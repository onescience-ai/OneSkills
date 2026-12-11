# description

先用回归 U-Net 给出高分辨率背景预测，再用条件扩散去噪预测随机残差。

# when_to_use

在粗网格条件有细网格目标的场降尺度任务使用。只评估背景场时使用均值分支，集合任务另评估随机残差。

# inputs

粗网格条件场 coarse。去噪分支还使用噪声场、条件信息与噪声尺度。

`RegressionUNet.forward` 的形参包括 `coarse`。`src/onescience/models/corrdiff/corrdiff.py:43`

# outputs

回归分支给出细网格均值，采样分支给出均值加随机残差的细网格成员。

`RegressionUNet.forward` 的源码返回分支包括 `F.interpolate(x, (self.output_size, self.output_size), mode='bilinear', align_corners=False)`。`src/onescience/models/corrdiff/corrdiff.py:43`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先检查回归和条件场对齐，再评估采样成员的误差和离散度。
3. 先确认粗场和均值的 batch 与通道对齐。分别留存均值误差、采样均值误差和成员离散度。

# constraints

条件场与目标细网格的通道和空间范围须一致。验证回归误差和多成员离散度时分别记录采样设定。

# next_phase_recommendation

更改输出变量时同时校对回归 out_channels 与条件拼接宽度。更改细网格分辨率时检查均值和残差的共同坐标。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`RegressionUNet.forward` 的形参包括 `coarse`。`src/onescience/models/corrdiff/corrdiff.py:43`

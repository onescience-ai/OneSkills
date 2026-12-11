# description

连续场训练中的概率评分、频带和空间邻域损失。

# when_to_use

高斯 CRPS 使用均值和尺度，集合 CRPS 直接使用成员。Energy 和 Variogram 重视事件坐标或依赖结构，不能混用配置。

# inputs

预测、目标及指标所需的集合成员轴、空间掩码或权重。

`BandpassReconstructionLoss.forward` 的形参包括 `low_prediction`、`high_prediction`、`target`、`mask`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`

# outputs

按选定 reduction 返回逐样本或逐场损失，或标量损失。

`BandpassReconstructionLoss.forward` 的源码返回分支包括 `weighted`、`weighted.sum()`、`weighted.sum() / torch.where(denominator > 0, denominator, torch.ones_like(denominator))`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 先统一损失归约与缺测处理，再验证完美预测及已知偏差的样本。
3. 先固定 reduction、成员轴、event 权重及缺测规则。用完美预测、同点双成员和带缺测样例检查结果。

# constraints

指标比较使用一致的归约轴、空间权重、缺测掩码和单位。

- `BandpassReconstructionLoss` 构造阶段条件 `isinstance(kernel_size, bool) or not isinstance(kernel_size, int) or kernel_size < 1 or (kernel_size % 2 == 0)` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`
- `BandpassReconstructionLoss` 构造阶段条件 `any((not math.isfinite(v) or v < 0 for v in (low_weight, high_weight)))` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`
- `BandpassReconstructionLoss` 构造阶段条件 `reduction not in ('none', 'mean', 'sum')` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`

# next_phase_recommendation

指标取值随公允集合修正、权重及有效点变化。不同成员数的比较需要保持分数定义和掩码可比。

# fallback

成员轴或权重无法确认时，用已知小样例分别核对逐样本值和标量归约。

入口不匹配时，从首个失败形参或字段追到实际实现。`BandpassReconstructionLoss.forward` 的形参包括 `low_prediction`、`high_prediction`、`target`、`mask`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`

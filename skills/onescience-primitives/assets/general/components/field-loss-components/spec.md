# component_info

连续场训练中的概率评分、频带和空间邻域损失。

实现入口包括 `BandpassReconstructionLoss`, `BernoulliGammaNLLLoss`, `bernoulli_gamma_nll`, `GaussianCRPSLoss`, `EnsembleCRPSLoss`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先统一损失归约与缺测处理，再验证完美预测及已知偏差的样本。

- `BandpassReconstructionLoss.forward` 调用的对象成员包括 `targets`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`
- `MMDLoss.forward` 调用的对象成员包括 `mmd_loss`。`src/onescience/modules/loss/stateloss.py:92`

# input_schema

预测、目标及指标所需的集合成员轴、空间掩码或权重。

- `BandpassReconstructionLoss.forward` 的形参包括 `low_prediction`、`high_prediction`、`target`、`mask`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`
- `BernoulliGammaNLLLoss.forward` 的形参包括 `wet_logits`、`shape`、`rate`、`target`、`mask`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:96`
- `bernoulli_gamma_nll` 的形参包括 `wet_logits`、`shape`、`rate`、`target`、`mask`、`reduction`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:17`
- `GaussianCRPSLoss.forward` 的形参包括 `mean`、`scale`、`target`。`src/onescience/modules/loss/crps.py:78`
- `EnsembleCRPSLoss.forward` 的形参包括 `forecasts`、`target`。`src/onescience/modules/loss/crps.py:89`
- `gaussian_crps` 的形参包括 `mean`、`scale`、`target`、`reduction`。`src/onescience/modules/loss/crps.py:27`
- `EnergyScoreLoss.forward` 的形参包括 `ensemble`、`target`、`mask`、`event_weights`。`src/onescience/modules/loss/energy_score.py:109`
- `energy_score` 的形参包括 `ensemble`、`target`、`mask`、`event_weights`、`fair`、`reduction`。`src/onescience/modules/loss/energy_score.py:14`
- `FocalFrequencyLoss.forward` 的形参包括 `prediction`、`target`。`src/onescience/modules/loss/focal_frequency_loss.py:39`

# output_schema

按选定 reduction 返回逐样本或逐场损失，或标量损失。

- `BandpassReconstructionLoss.forward` 的源码返回分支包括 `weighted`、`weighted.sum()`、`weighted.sum() / torch.where(denominator > 0, denominator, torch.ones_like(denominator))`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`
- `BernoulliGammaNLLLoss.forward` 的源码返回分支包括 `bernoulli_gamma_nll(wet_logits, shape, rate, target, mask, self.reduction)`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:96`
- `bernoulli_gamma_nll` 的源码返回分支包括 `score`、`score.sum()`、`score.sum() / valid.sum().clamp_min(1)`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:17`
- `GaussianCRPSLoss.forward` 的源码返回分支包括 `gaussian_crps(mean, scale, target, self.reduction)`。`src/onescience/modules/loss/crps.py:78`
- `EnsembleCRPSLoss.forward` 的源码返回分支包括 `ensemble_crps(forecasts, target, self.member_dim, self.fair, self.reduction)`。`src/onescience/modules/loss/crps.py:89`
- `gaussian_crps` 的源码返回分支包括 `_reduce(difference * cdf_term + scale * (density_twice - 1 / math.sqrt(math.pi)), reduction)`。`src/onescience/modules/loss/crps.py:27`
- `EnergyScoreLoss.forward` 的源码返回分支包括 `energy_score(ensemble, target, mask, event_weights, self.fair, self.reduction)`。`src/onescience/modules/loss/energy_score.py:109`
- `energy_score` 的源码返回分支包括 `score`、`score.sum()`、`score.sum() / valid.any(-1).sum().clamp_min(1)`。`src/onescience/modules/loss/energy_score.py:14`
- `FocalFrequencyLoss.forward` 的源码返回分支包括 `loss`、`loss.sum()`、`loss.mean()`。`src/onescience/modules/loss/focal_frequency_loss.py:39`

# parameters

概率评分区分成员轴、有效位置掩码及归约方式。CRPS 区分高斯参数入口和集合预测入口。

- `BandpassReconstructionLoss` 的构造或函数参数包括 `kernel_size=5`、`reduction='mean'`、`low_weight=1.0`、`high_weight=1.0`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`
- `BernoulliGammaNLLLoss` 的构造或函数参数包括 `reduction='mean'`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:87`
- `bernoulli_gamma_nll` 的构造或函数参数包括 `mask=None`、`reduction='mean'`、`wet_logits`、`shape`、`rate`、`target`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:17`
- `GaussianCRPSLoss` 的构造或函数参数包括 `reduction='mean'`。`src/onescience/modules/loss/crps.py:71`
- `EnsembleCRPSLoss` 的构造或函数参数包括 `member_dim=0`、`reduction='mean'`、`fair=False`。`src/onescience/modules/loss/crps.py:82`
- `gaussian_crps` 的构造或函数参数包括 `scale`、`reduction='mean'`、`mean`、`target`。`src/onescience/modules/loss/crps.py:27`
- `EnergyScoreLoss` 的构造或函数参数包括 `reduction='mean'`、`fair=False`。`src/onescience/modules/loss/energy_score.py:100`
- `energy_score` 的构造或函数参数包括 `mask=None`、`reduction='mean'`、`ensemble`、`target`、`event_weights=None`、`fair=False`。`src/onescience/modules/loss/energy_score.py:14`
- `FocalFrequencyLoss` 的构造或函数参数包括 `reduction='mean'`、`alpha=1.0`。`src/onescience/modules/loss/focal_frequency_loss.py:17`
- `SoftFSSLoss` 的构造或函数参数包括 `reduction='mean'`、`threshold`、`temperature=1.0`、`neighborhood=3`。`src/onescience/modules/loss/fractions_skill_loss.py:18`

# key_dependencies

相关源码可见外部导入 `geomloss`、`torch`。

# usage_and_risks

指标比较使用一致的归约轴、空间权重、缺测掩码和单位。

- `BandpassReconstructionLoss` 构造阶段条件 `isinstance(kernel_size, bool) or not isinstance(kernel_size, int) or kernel_size < 1 or (kernel_size % 2 == 0)` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`
- `BandpassReconstructionLoss` 构造阶段条件 `any((not math.isfinite(v) or v < 0 for v in (low_weight, high_weight)))` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`
- `BandpassReconstructionLoss` 构造阶段条件 `reduction not in ('none', 'mean', 'sum')` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:19`
- `BandpassReconstructionLoss.forward` 条件 `low_prediction.shape != target.shape or high_prediction.shape != target.shape` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`
- `BandpassReconstructionLoss.forward` 条件 `not torch.isfinite(low_prediction).all() or not torch.isfinite(high_prediction).all()` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`
- `BandpassReconstructionLoss.forward` 条件 `not torch.isfinite(weights).all() or (weights < 0).any()` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bandpass_reconstruction.py:50`
- `BernoulliGammaNLLLoss` 构造阶段条件 `reduction not in ('none', 'mean', 'sum')` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:87`
- `bernoulli_gamma_nll` 条件 `reduction not in ('none', 'mean', 'sum')` 成立时抛出 `ValueError`。`src/onescience/modules/loss/bernoulli_gamma_loss.py:17`

指标取值随公允集合修正、权重及有效点变化。不同成员数的比较需要保持分数定义和掩码可比。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.field-loss-components`。

- `src/onescience/modules/loss/bandpass_reconstruction.py`
- `src/onescience/modules/loss/bernoulli_gamma_loss.py`
- `src/onescience/modules/loss/crps.py`
- `src/onescience/modules/loss/energy_score.py`
- `src/onescience/modules/loss/focal_frequency_loss.py`
- `src/onescience/modules/loss/fractions_skill_loss.py`
- `src/onescience/modules/loss/hydrological.py`
- `src/onescience/modules/loss/stateloss.py`
- `src/onescience/modules/loss/variogram_score.py`

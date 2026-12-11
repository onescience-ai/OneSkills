# launch

在预测和标签对齐后选损失。高斯 CRPS 输入均值和尺度，集合评分输入成员轴，空间评分还需匹配掩码和窗口定义。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.loss.crps import gaussian_crps
from onescience.modules.loss.crps import ensemble_crps
from onescience.modules.loss.energy_score import EnergyScoreLoss
from onescience.modules.loss.fractions_skill_loss import SoftFSSLoss

print("onescience.modules.loss.crps.gaussian_crps", inspect.signature(gaussian_crps))
print("onescience.modules.loss.crps.ensemble_crps", inspect.signature(ensemble_crps))
print("onescience.modules.loss.energy_score.EnergyScoreLoss", inspect.signature(EnergyScoreLoss))
print("onescience.modules.loss.energy_score.EnergyScoreLoss.forward", inspect.signature(EnergyScoreLoss.forward))
print("onescience.modules.loss.fractions_skill_loss.SoftFSSLoss", inspect.signature(SoftFSSLoss))
print("onescience.modules.loss.fractions_skill_loss.SoftFSSLoss.forward", inspect.signature(SoftFSSLoss.forward))
PY
```

先用完全命中目标的两个相同成员验证经验 CRPS，显式指定成员轴及归约方式。

```python
import torch
from onescience.modules.loss.crps import ensemble_crps

target = torch.tensor([1.0, 3.0])
forecasts = target.repeat(2, 1)
score = ensemble_crps(forecasts, target, member_dim=0, reduction="none")
torch.testing.assert_close(score, torch.zeros_like(target))
```

# input_schema

CRPS 分别接收高斯 mean/scale/target 或带 member_dim 的预测集合和 target。Energy/Variogram 使用事件布局和有效掩码，邻域损失核对网格。

# runtime_interfaces

gaussian_crps 与 ensemble_crps 支持按 reduction 输出逐值或标量。EnergyScoreLoss、SoftFSSLoss 使用各自的 mask、参数和布局。

- `modules.loss.crps.gaussian_crps` 的调用边界为 `gaussian_crps(mean, scale, target, reduction='mean')`。`src/onescience/modules/loss/crps.py:27`
- `modules.loss.crps.ensemble_crps` 的调用边界为 `ensemble_crps(forecasts, target, member_dim=0, fair=False, reduction='mean')`。`src/onescience/modules/loss/crps.py:45`
- `modules.loss.energy_score.EnergyScoreLoss` 的调用边界为 `forward(self, ensemble, target, mask=None, event_weights=None)`。`src/onescience/modules/loss/energy_score.py:100`
- `modules.loss.fractions_skill_loss.SoftFSSLoss` 的调用边界为 `forward(self, prediction: Tensor, target: Tensor, mask: Tensor | None=None)`。`src/onescience/modules/loss/fractions_skill_loss.py:18`

# main_functions

高斯 CRPS 使用解析形式，集合算法沿成员维处理。Energy/Variogram 重视事件距离或依赖结构，分数语义随选择变化。

# execution_resources

需要 PyTorch。解析小样本可检查 reduction 和缺测权重；集合规模、事件维及邻域窗口影响计算。

# operation_limits

集合 target 要匹配去除成员维后的形状，fair 模式至少两个成员。Gaussian scale 要为正，时空权重须在比较时保持一致。

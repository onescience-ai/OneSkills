# launch

恢复器由预测模型选择。patch 输出需按下游网格还原，守恒修正使用与物理量、经纬网格和参考均值匹配的数据。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.recovery.conservation import GlobalMeanCorrector
from onescience.modules.recovery.onerecovery import OneRecovery

print("onescience.modules.recovery.conservation.GlobalMeanCorrector", inspect.signature(GlobalMeanCorrector))
print("onescience.modules.recovery.conservation.GlobalMeanCorrector.forward", inspect.signature(GlobalMeanCorrector.forward))
print("onescience.modules.recovery.onerecovery.OneRecovery", inspect.signature(OneRecovery))
print("onescience.modules.recovery.onerecovery.OneRecovery.forward", inspect.signature(OneRecovery.forward))
PY
```

# input_schema

GlobalMeanCorrector 的场和目标均值需使用同一物理量、空间轴及经纬网格度量。patch 恢复分支要求准确的 token 布局。

- GlobalMeanCorrector 使用有限浮点 field[...,H,W] 和可广播到 field.shape[:-2] 的 target_mean。纬度权重用 [H,1] 以便广播到 [H,W]。

# runtime_interfaces

OneRecovery 按 style 透传。守恒分支恢复目标全局均值；patch 分支把隐藏 token 还原到目标变量网格。

- 默认模式加常量偏移使全局均值匹配 target_mean。nonnegative=True 先裁剪负值再重标，裁剪后的均值为零时用目标均值作为均匀场。

- `modules.recovery.conservation.GlobalMeanCorrector` 的调用边界为 `forward(self, field, target_mean, weights=None)`。`src/onescience/modules/recovery/conservation.py:14`
- `modules.recovery.onerecovery.OneRecovery` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/recovery/onerecovery.py:16`

# main_functions

守恒纠正使用配置限定的聚合维和权重，patch 层按原空间映射重排。

# execution_resources

需要 PyTorch。天气场验证时保留面积权重、海陆掩码或有效区域，以及用于参考的均值来源。

# operation_limits

算术均值和面积加权均值含义不同。比较修正前后场时先确认采用的是同一单位、区域和经纬度排列。

- 权重需有限、非负，每个场的总权重为正。nonnegative=True 时目标均值不能为负。

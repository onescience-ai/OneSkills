# launch

Xihe 以变量或特征分组构造注意力与融合。先按模型规定确认分组及还原次序，分布式阶段额外需要传通信上下文。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.attention.xihefeaturegroupattention import FeatureGroupingAttention
from onescience.modules.attention.xihefeatureungroupattention import FeatureUngroupingAttention
from onescience.modules.fuser.xihedistributedfuser import XiheDistributedFuser

print("onescience.modules.attention.xihefeaturegroupattention.FeatureGroupingAttention", inspect.signature(FeatureGroupingAttention))
print("onescience.modules.attention.xihefeaturegroupattention.FeatureGroupingAttention.forward", inspect.signature(FeatureGroupingAttention.forward))
print("onescience.modules.attention.xihefeatureungroupattention.FeatureUngroupingAttention", inspect.signature(FeatureUngroupingAttention))
print("onescience.modules.attention.xihefeatureungroupattention.FeatureUngroupingAttention.forward", inspect.signature(FeatureUngroupingAttention.forward))
print("onescience.modules.fuser.xihedistributedfuser.XiheDistributedFuser", inspect.signature(XiheDistributedFuser))
print("onescience.modules.fuser.xihedistributedfuser.XiheDistributedFuser.forward", inspect.signature(XiheDistributedFuser.forward))
PY
```

# input_schema

分组 attention 使用父模型的变量或特征分组，按组保存 token 序。分布式实现还需要分片和通信配置。

# runtime_interfaces

FeatureGroupingAttention 和 FeatureUngroupingAttention 完成组和原布局之间的表示变化，XiheDistributedFuser 用相应分片融合。

- `modules.attention.xihefeaturegroupattention.FeatureGroupingAttention` 的调用边界为 `forward(self, obj, mask=None)`。`src/onescience/modules/attention/xihefeaturegroupattention.py:6`
- `modules.attention.xihefeatureungroupattention.FeatureUngroupingAttention` 的调用边界为 `forward(self, obj, mask=None)`。`src/onescience/modules/attention/xihefeatureungroupattention.py:4`
- `modules.fuser.xihedistributedfuser.XiheDistributedFuser` 的调用边界为 `forward(self, obj)`。`src/onescience/modules/fuser/xihedistributedfuser.py:10`

# main_functions

先按既定组处理特征，再按上游提供的还原规则组织结果。分布式路径同时对齐通信中的分组。

# execution_resources

需要 PyTorch 与选定并行环境。监控分组数、每组窗口和通信缓冲，先校验单阶段输入输出。

# operation_limits

重排行列会破坏分组还原。要检查同一组定义、窗口与排列能否在阶段间保持，并对照下游通道解释。

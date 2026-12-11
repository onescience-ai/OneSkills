# launch

DeepONet 可按工况、时间和位置查询流场，自回归入口按当前场、工况和坐标组织输入。网格卷积路线用 UNet。比较基线时固定数据划分和输出物理量。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.cfdbench.deeponet import DeepONet
from onescience.models.cfdbench.auto_deeponet import AutoDeepONet
from onescience.models.cfdbench.unet import UNet

print("onescience.models.cfdbench.deeponet.DeepONet", inspect.signature(DeepONet))
print("onescience.models.cfdbench.deeponet.DeepONet.forward", inspect.signature(DeepONet.forward))
print("onescience.models.cfdbench.auto_deeponet.AutoDeepONet", inspect.signature(AutoDeepONet))
print("onescience.models.cfdbench.auto_deeponet.AutoDeepONet.forward", inspect.signature(AutoDeepONet.forward))
print("onescience.models.cfdbench.unet.UNet", inspect.signature(UNet))
print("onescience.models.cfdbench.unet.UNet.forward", inspect.signature(UNet.forward))
PY
```

# input_schema

直接 DeepONet 使用工况参数、时间和查询索引。AutoDeepONet 的一步前向使用当前场、工况和查询索引，时序通过多次反馈推进。UNet 接收按对应示例组织的规则网格特征。

- DeepONet.forward 另收时间 t 与可选 label、query_idxs。省略 query_idxs 时依赖 label 的空间尺寸来随机取点。
- AutoDeepONet.forward 的 inputs 是 (B,C,H,W)，内部选择 inputs[:,0]，并将其展平后和 case_params 拼接。query_idxs 的每行是实际网格索引。

# runtime_interfaces

选择直接场查询、一步预测或 generate 多步反馈。将不同基线的输出转换到同一位置索引和物理量后再比较。

- AutoDeepONet 的返回是字典。有 label 时返回 preds 与 loss，当前实现只评估第一个流场通道。无 label 时对 preds 执行 (B,1,H,W) 恢复。子集查询应先验证能否走该 reshape。
- DeepONet.forward 的签名位于 src/onescience/models/cfdbench/deeponet.py:153。AutoDeepONet 的输入和返回位于 src/onescience/models/cfdbench/auto_deeponet.py:76。

- `models.cfdbench.deeponet.DeepONet` 的调用边界为 `forward(self, case_params: Tensor, t: Tensor, label: Optional[Tensor]=None, query_idxs: Optional[Tensor]=None)`。`src/onescience/models/cfdbench/deeponet.py:13`
- `models.cfdbench.auto_deeponet.AutoDeepONet` 的调用边界为 `forward(self, inputs: Tensor, case_params: Tensor, label: Optional[Tensor]=None, mask: Optional[Tensor]=None, query_idxs: Optional[Tensor]=None)`。`src/onescience/models/cfdbench/auto_deeponet.py:19`
- `models.cfdbench.unet.UNet` 的调用边界为 `forward(self, inputs: Tensor, case_params: Tensor, mask: Optional[Tensor]=None, label: Optional[Tensor]=None)`。`src/onescience/models/cfdbench/unet.py:11`

# main_functions

DeepONet 的 branch 编码工况，trunk 编码查询。自回归入口把物理状态反馈到下一步；卷积分支在网格上更新场。

# execution_resources

需配套 CFDBench 数据划分以及每个基线的工况编码和归一化统计。闭环运行成本随步数和评估网格增长。

# operation_limits

直接查询误差和闭环误差分别报告。切勿因张量元素数相同就交换展平的点序和二维网格序。

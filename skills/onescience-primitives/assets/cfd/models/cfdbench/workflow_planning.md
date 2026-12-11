# description

CFDBench 提供直接回归和自回归两类流场基线，覆盖 FFN、DeepONet、CNN 和 U-Net 路线。

# when_to_use

稳态坐标查询和非稳态自回归所需数据不同。先区分直接预测结果和逐步反馈结果。

# inputs

依模型提供几何、参数、坐标及可选历史场，自回归变体还需时间输入。

`DeepONet.forward` 的形参包括 `case_params`、`t`、`label`、`query_idxs`。`src/onescience/models/cfdbench/deeponet.py:153`

# outputs

直接模型估计目标流场，自回归模型预测后续状态。

`DeepONet.forward` 的源码返回分支包括 `dict(preds=preds, loss=loss)`、`dict(preds=preds)`。`src/onescience/models/cfdbench/deeponet.py:153`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 明确使用坐标查询还是格点预测，匹配稳态和自回归数据入口，按统一工况比较误差。
3. 把几何和流场按同一顺序提供给所有基线，分开统计稳态场误差与闭环递推误差。

# constraints

直接预测和自回归模型采用不同输入组织。用同一工况、变量顺序、归一化和 rollout 步数比较。

- `DeepONet.forward` 断言 `label is not None`。`src/onescience/models/cfdbench/deeponet.py:153`
- `DeepONet.forward` 断言 `preds.shape == labels.shape`。`src/onescience/models/cfdbench/deeponet.py:153`
- `AutoEDeepONet.forward` 断言 `preds.shape == labels.shape`。`src/onescience/models/cfdbench/auto_edeeponet.py:66`

# next_phase_recommendation

要改变预测步长先调整历史组织和反馈路径。改变空间查询方式时校对对应模型的坐标或网格输入。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`DeepONet.forward` 的形参包括 `case_params`、`t`、`label`、`query_idxs`。`src/onescience/models/cfdbench/deeponet.py:153`

# description

PDENNEval 提供按 PDE 维度组织的 DeepONet、FNO、PINO 骨干、MPNN、U-Net 与 UNO 实现。

# when_to_use

需要同一 PDE 数据上的多模型对照时检查各基线是否支持相同的维度、网格和目标。

# inputs

各 PDE 实现要求的函数采样、查询坐标、规则网格张量或图。

`DeepONet.forward` 的形参包括 `inputs`。`src/onescience/models/pdenneval/deeponet.py:100`

# outputs

按具体算子返回场预测，PINO 的 PDE 残差由训练端评估。

`DeepONet.forward` 的源码返回分支包括 `x`。`src/onescience/models/pdenneval/deeponet.py:100`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 固定数据划分、维度及误差口径后选择基线，启用物理残差时核对坐标与方程。
3. 按同一划分与归一化比较。启用 PINO 时分别报告数据误差与使用原方程计算的物理残差。

# constraints

共享数据划分、网格与误差定义后再比较。PINO 物理残差来自训练流程及方程配置。

- `DeepONet.forward` 条件 `x_func.shape[-1] != x_loc.shape[-1]` 成立时抛出 `AssertionError`。`src/onescience/models/pdenneval/deeponet.py:100`
- `FNO2d` 构造阶段断言 `len(pad_ratio) == 2`。`src/onescience/models/pdenneval/pino_fno.py:247`

# next_phase_recommendation

更改问题维度、坐标采样或边界条件时，先检查各算子变体的输入布局和损失实现。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`DeepONet.forward` 的形参包括 `inputs`。`src/onescience/models/pdenneval/deeponet.py:100`

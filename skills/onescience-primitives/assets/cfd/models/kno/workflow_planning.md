# description

KNO 在潜空间进行 Koopman 谱推进，含一维、二维和 Navier–Stokes 变体。

# when_to_use

规则网格场可选 KNO1D 或 KNO2D；Navier–Stokes 路线先确认点输入能按要求组织成网格。

# inputs

规则栅格历史，Navier–Stokes 入口接收 pos 与 fx 并组织点特征。

`KNO1D.forward` 的形参包括 `x`。`src/onescience/models/kno/kno.py:47`

# outputs

KNO1D 和 KNO2D 返回预测与重建二元组。KNO2DNavierStokes 返回点级预测。

`KNO1D.forward` 的源码返回分支包括 元组 `(self.dec(latent), x_reconstruct)`。`src/onescience/models/kno/kno.py:47`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 按网格维度选择入口，分别检验重建与预测，在同一空间采样上比较闭环误差。
3. 分开检查预测与重建二元组，随后用同一布局做多步误差测试。Navier–Stokes 版本检查点序。

# constraints

按变体保留输入网格布局和历史长度。多步评估时核对重建误差与预测误差。

- `KNO1D` 构造阶段条件 `self.decompose < 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:20`
- `KNO2D` 构造阶段条件 `self.decompose < 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:62`
- `KNO2DNavierStokes` 构造阶段条件 `int(output_channels) != 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:109`

# next_phase_recommendation

改模态数先核对网格尺寸与空间轴。改历史长度后同步调整输入通道和预测几何。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`KNO1D.forward` 的形参包括 `x`。`src/onescience/models/kno/kno.py:47`

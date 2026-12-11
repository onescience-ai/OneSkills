# description

Koopman 模型的状态编码和谱推进组件。

# when_to_use

选择 `EncoderMLP`, `DecoderMLP`, `EncoderConv1D`, `KoopmanOperator1D`, `KoopmanOperator2D` 所属实现时，需要按任务数据和预期输出核对下列条件。

先以可解析模态核对演化，再通过解码器比较重建和多步误差。

# inputs

与构造模态数和轴布局匹配的场或潜在状态。

`EncoderMLP.forward` 的形参包括 `x`。`src/onescience/modules/koopman/encoding.py:23`

# outputs

编码后的潜在场或经谱演化的状态。

`EncoderMLP.forward` 的源码返回分支包括 `self.layer(x)`。`src/onescience/modules/koopman/encoding.py:23`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 先以可解析模态核对演化，再通过解码器比较重建和多步误差。
3. 用可解析的简化场或固定网格任务测试输入输出，再检查边界与内部区域的差异。

# constraints

保留训练用网格和截断模态，多步推进时检查漂移。

- `KoopmanOperator1D` 构造阶段条件 `min(self.op_size, self.modes_x) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:7`
- `KoopmanOperator1D.forward` 条件 `x.ndim != 3 or x.shape[1] != self.op_size` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:31`
- `KoopmanOperator2D` 构造阶段条件 `min(self.op_size, self.modes_x, self.modes_y) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:46`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`EncoderMLP.forward` 的形参包括 `x`。`src/onescience/modules/koopman/encoding.py:23`

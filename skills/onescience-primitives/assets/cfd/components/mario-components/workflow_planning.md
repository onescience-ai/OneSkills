# description

MARIO 的几何编码器、Fourier 位置特征、超网络、神经场和解码器。

# when_to_use

选择 `MarioDecoder`, `FourierFeatures`, `GeometryEncoder`, `ModulatedNeuralField`, `masked_mse` 所属实现时，需要按任务数据和预期输出核对下列条件。

追踪几何编码到神经场的坐标归一化，用同一查询点和有效掩码验证解码。

# inputs

几何特征、空间坐标或条件向量，视编码器、超网络与解码器而定。

`MarioDecoder.forward` 的形参包括 `local_x`、`condition`。`src/onescience/modules/decoder/mario_decoder.py:48`

# outputs

几何潜在特征、条件参数、查询场值或掩码损失。

`MarioDecoder.forward` 的源码返回分支包括 `self.field(local_x, condition)`。`src/onescience/modules/decoder/mario_decoder.py:48`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 追踪几何编码到神经场的坐标归一化，用同一查询点和有效掩码验证解码。
3. 用可解析的简化场或固定网格任务测试输入输出，再检查边界与内部区域的差异。

# constraints

用一致的坐标范围、几何条件和 mask 比较重建与查询结果。 模型包的原语 ID 为 `cfd.models.mario`。

- `MarioDecoder` 构造阶段条件 `self.local_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `MarioDecoder` 构造阶段条件 `self.output_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `MarioDecoder` 构造阶段条件 `self.condition_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`MarioDecoder.forward` 的形参包括 `local_x`、`condition`。`src/onescience/modules/decoder/mario_decoder.py:48`

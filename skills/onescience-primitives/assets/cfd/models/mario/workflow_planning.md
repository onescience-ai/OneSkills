# description

MARIO 的模型包保留几何编码器、条件神经场、解码器和损失的兼容导出，各组件实现在 modules 中。

# when_to_use

已有几何条件并对任意查询坐标预测场时，沿几何编码器到条件神经场组织入口。

# inputs

上游构造的几何、坐标、可选条件及掩码，按各组件接口传递。

`GeometryEncoder.encode` 的形参包括 `coords`、`sdf`、`mask`、`steps`、`inner_lr`、`create_graph`。`src/onescience/modules/encoder/mario_encoder.py:55`

# outputs

几何表征、查询坐标处的预测或掩码损失，取决于被调用组件。

`GeometryEncoder.encode` 的源码返回分支包括 `latent`。`src/onescience/modules/encoder/mario_encoder.py:55`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 从 MARIO 模型包的具体导出定位编码器、超网络及解码器，统一采样坐标和掩码约定。
3. 检查同一坐标归一化能重建训练采样点，验证有效掩码，不把无效区误差混入统计。

# constraints

用同一坐标基准处理观测点、查询点及边界。区别网格表征与查询点输出。

- `GeometryEncoder` 构造阶段条件 `self.latent_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:14`
- `GeometryEncoder.encode` 条件 `coords.ndim != 3 or coords.shape[-1] != 2` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `GeometryEncoder.encode` 条件 `sdf.shape != (*coords.shape[:2], 1)` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:55`

# next_phase_recommendation

替换几何编码时同步检查 HyperNetwork 与神经场输入宽度。改变采样坐标时保留几何与查询轴的对应。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`GeometryEncoder.encode` 的形参包括 `coords`、`sdf`、`mask`、`steps`、`inner_lr`、`create_graph`。`src/onescience/modules/encoder/mario_encoder.py:55`

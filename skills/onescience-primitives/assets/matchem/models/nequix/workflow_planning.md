# description

NequixTorch 在 PyTorch 中实现等变原子图卷积，提供模型加载入口和图级输出。

# when_to_use

以 NequixTorch 原生模型做原子图势，权重、图和等变后端由同一仓库版本提供。

# inputs

与 NequixTorch 及其图构建匹配的原子结构。

`NequixTorchConvolution.forward` 的形参包括 `features`、`species`、`sh`、`radial_basis`、`senders`、`receivers`。`src/onescience/models/nequix/model.py:458`

# outputs

由模型图级前向计算返回的预测属性。

`NequixTorchConvolution.forward` 的源码返回分支包括 `self.gate(features)`。`src/onescience/models/nequix/model.py:458`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 对齐 e3nn 版本、训练权重和图字段，检查周期位移、批索引及力张量。
3. 在原子图的重排和周期等价构型上对照能量和力，记录批次构图与位移方向。

# constraints

匹配 e3nn 后端、原子图字段和训练权重。检查周期位移和力的张量形状。

- `NequixTorchConvolution` 构造阶段断言 `not index_weights`。`src/onescience/models/nequix/model.py:346`

# next_phase_recommendation

更改邻接或读取头前确定模型输出约定。更换 e3nn 版本时在固定结构上做数值对比。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`NequixTorchConvolution.forward` 的形参包括 `features`、`species`、`sh`、`radial_basis`、`senders`、`receivers`。`src/onescience/models/nequix/model.py:458`

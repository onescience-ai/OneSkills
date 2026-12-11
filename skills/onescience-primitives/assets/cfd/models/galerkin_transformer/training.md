# Galerkin Transformer 模型训练知识

原论文以 Burgers、Darcy 等 PDE 数据比较 Galerkin、Fourier 与 softmax 注意力。 本库接口见[模型规格](spec.md)与[使用说明](usage.md)。

## 损失与监督

### 解场误差与 Sobolev 正则

论文的监督目标基于数值解，还可加入导数正则以保留空间变化。原作者 Darcy 示例的 `WeightedL2Loss2d` 由同一网格尺度参数控制训练与度量，验证时可独立报告解场误差。使用导数项应保持网格步长与导数分量的构造一致。

## 训练配方

### 百轮 OneCycle 对照

论文对等参数量注意力模型使用 Adam、100 轮 OneCycle 训练。学习率在第 30 轮达到峰值，多数模型峰值为 1e-3，二维任务的 ST 和 FT 以 5e-4 运行。1D 的批大小随分辨率改变，2D 示例用 4。对照应同时对齐损失和调度预算。


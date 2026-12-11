# 接入和检查 DeepXDE 训练

1. 固定 `DDE_BACKEND` 后导入 DeepXDE，记录框架版本和自动微分模式。把坐标和输出分量映射到 PDE 函数采用的索引。对坐标为 `(x,t)` 的标量热方程，官方示例用 `dde.grad.jacobian(y, x, i=0, j=1)` 取时间导数，`dde.grad.hessian(y, x, i=0, j=0)` 取空间二阶导数。对其他坐标顺序重新绑定索引。
2. 分别绑定空间内部、边界、初始面和观测样本。先在已知解析函数上检查导数索引和残差符号，再检查每项条件的样本、输出分量与损失顺序。DeepXDE 1.15.0 的 `PDE` 默认训练和测试共用边界点。任务要求独立误差时，使用独立评估点及约定的误差，而不是把内部测试损失直接当作独立结论。
3. 逆问题阶段切换优化器时在新 `compile` 中重传外部变量及所需损失配置。确认该后端支持候选优化器，区分保留当前模型参数和重建优化器状态。1.15.0 的 PyTorch L-BFGS 实现会合并外部参数与网络参数，启用 L2 时也可能给外部变量施加正则化。
4. 根据当前协议检查损失分量和科学误差，并记录阶段边界、优化器和外部参数。OpenScience 的 Adam 到 L-BFGS 示例可作为备选路线。采用的停止条件、权重和采样策略取自本任务的约定或证据。

[DeepXDE 官方示例](https://github.com/lululxvi/deepxde/tree/v1.15.0/docs/demos) · [损失与条件样本实现](https://github.com/lululxvi/deepxde/blob/v1.15.0/deepxde/data/pde.py#L181) · [PyTorch 参数组与优化器实现](https://github.com/lululxvi/deepxde/blob/v1.15.0/deepxde/model.py#L362)

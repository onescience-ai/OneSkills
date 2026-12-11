# DeepXDE PINN 训练接口

本卡接口核对基线为 DeepXDE 1.15.0。先确定 DeepXDE、后端及自动微分模式。以下残差接口示例按 PyTorch 默认反向模式说明。JAX 或前向自动微分按其对应签名核对。

| 任务约束 | 接口与含义 |
|---|---|
| 定常方程 | `dde.data.PDE(geometry, pde, bcs, ...)`，绑定几何、残差函数与条件列表。 |
| 时变方程 | `dde.data.TimePDE(geomtime, pde, bcs, ...)` 增加初始样本 `num_initial`，初值条件与边界条件均经 `bcs` 传入。 |
| 点值观测 | `dde.icbc.PointSetBC(points, values, component=...)` 将坐标、观测和目标输出分量绑定。 |
| 逆问题未知参数 | 在 PyTorch 的残差中使用 `dde.Variable`，并在每次 `model.compile` 的 `external_trainable_variables` 中注册。TensorFlow compat v1 的源码会自动收集这类变量。JAX 的未知量采用不同的残差输入约定。 |

`PDE.losses` 先返回残差函数所列的各个误差，随后按 `bcs` 的顺序追加条件误差。将 PDE、边界、初始或观测各项标成名称，按实际顺序绑定 `loss_weights`，核对长度和适用范围。若模型或后端额外加入正则项，按该版本真实损失向量核验权重。物理方程、系数、权重和配点预算来自当前任务与证据。

[OpenScience PINN 技能](https://github.com/synthetic-sciences/openscience/blob/fea7c5e8c5b710069a765cb07fbfea844440fb6b/backend/cli/skills/physics/pinn-training/SKILL.md) · [DeepXDE 1.15.0 PDE 数据实现](https://github.com/lululxvi/deepxde/blob/v1.15.0/deepxde/data/pde.py#L138) · [编译接口](https://github.com/lululxvi/deepxde/blob/v1.15.0/deepxde/model.py#L60)

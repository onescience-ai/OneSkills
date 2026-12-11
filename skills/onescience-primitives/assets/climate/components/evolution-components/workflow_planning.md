# description

通过数值或神经演化模块推进状态，其中一支用于临近预报。

# when_to_use

选择 `NeuralODEIntegrator`, `nowcastnet`, `nowcastnet` 所属实现时，需要按任务数据和预期输出核对下列条件。

先检验一步推进的状态布局和时间间隔，再比较递推误差。

# inputs

当前状态、演化步长与各实现所需驱动量。

`NeuralODEIntegrator.forward` 的形参包括 `y0`、`times`。`src/onescience/modules/evolution/neural_ode.py:44`

# outputs

模型推进后的下一状态或演化场。

`NeuralODEIntegrator.forward` 的源码返回分支包括 `torch.stack(outputs)`。`src/onescience/modules/evolution/neural_ode.py:44`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先检验一步推进的状态布局和时间间隔，再比较递推误差。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

积分器或模型规定时间步与演化方式。状态布局和边界来自上游。

- `NeuralODEIntegrator` 构造阶段条件 `not callable(func)` 成立时抛出 `TypeError`。`src/onescience/modules/evolution/neural_ode.py:14`
- `NeuralODEIntegrator` 构造阶段条件 `method not in ('euler', 'rk4')` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:14`
- `NeuralODEIntegrator` 构造阶段条件 `isinstance(steps_per_interval, bool) or not isinstance(steps_per_interval, int) or steps_per_interval < 1` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:14`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`NeuralODEIntegrator.forward` 的形参包括 `y0`、`times`。`src/onescience/modules/evolution/neural_ode.py:44`

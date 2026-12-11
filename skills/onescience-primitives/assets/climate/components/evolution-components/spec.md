# component_info

通过数值或神经演化模块推进状态，其中一支用于临近预报。

实现入口包括 `NeuralODEIntegrator`, `nowcastnet`, `nowcastnet`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先检验一步推进的状态布局和时间间隔，再比较递推误差。

- `NeuralODEIntegrator.forward` 调用的对象成员包括 `_derivative`。`src/onescience/modules/evolution/neural_ode.py:44`
- `nowcastnet.forward` 调用的对象成员包括 `inc`、`down1`、`down2`、`down3`、`down4`、`up1`、`up2`、`up3`、`up4`。`src/onescience/modules/evolution/nowcastnet.py:32`
- `nowcastnet.forward` 调用的对象成员包括 `inc`、`down1`、`down2`、`down3`、`down4`、`up1`、`up2`、`up3`、`up4`。`src/onescience/modules/evolution/oneevolution.py:32`

# input_schema

当前状态、演化步长与各实现所需驱动量。

- `NeuralODEIntegrator.forward` 的形参包括 `y0`、`times`。`src/onescience/modules/evolution/neural_ode.py:44`
- `nowcastnet.forward` 的形参包括 `x`。`src/onescience/modules/evolution/nowcastnet.py:32`
- `nowcastnet.forward` 的形参包括 `x`。`src/onescience/modules/evolution/oneevolution.py:32`

# output_schema

模型推进后的下一状态或演化场。

- `NeuralODEIntegrator.forward` 的源码返回分支包括 `torch.stack(outputs)`。`src/onescience/modules/evolution/neural_ode.py:44`
- `nowcastnet.forward` 的源码返回分支包括 元组 `(x, v)`。`src/onescience/modules/evolution/nowcastnet.py:32`
- `nowcastnet.forward` 的源码返回分支包括 元组 `(x, v)`。`src/onescience/modules/evolution/oneevolution.py:32`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `NeuralODEIntegrator` 的构造或函数参数包括 `steps_per_interval=1`、`func`、`method='rk4'`。`src/onescience/modules/evolution/neural_ode.py:14`
- `nowcastnet` 的构造或函数参数包括 `n_channels`、`n_classes`、`base_c=64`、`bilinear=True`。`src/onescience/modules/evolution/nowcastnet.py:4`
- `nowcastnet` 的构造或函数参数包括 `n_channels`、`n_classes`、`base_c=64`、`bilinear=True`。`src/onescience/modules/evolution/oneevolution.py:4`
- `OneEvolution` 的构造或函数参数包括 `style='nowcastnet'`。`src/onescience/modules/evolution/oneevolution.py:53`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

积分器或模型规定时间步与演化方式。状态布局和边界来自上游。

- `NeuralODEIntegrator` 构造阶段条件 `not callable(func)` 成立时抛出 `TypeError`。`src/onescience/modules/evolution/neural_ode.py:14`
- `NeuralODEIntegrator` 构造阶段条件 `method not in ('euler', 'rk4')` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:14`
- `NeuralODEIntegrator` 构造阶段条件 `isinstance(steps_per_interval, bool) or not isinstance(steps_per_interval, int) or steps_per_interval < 1` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:14`
- `NeuralODEIntegrator.forward` 条件 `not y0.is_floating_point() or y0.numel() == 0` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:44`
- `NeuralODEIntegrator.forward` 条件 `times.ndim != 1 or times.numel() == 0 or (not torch.isfinite(times).all())` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:44`
- `NeuralODEIntegrator.forward` 条件 `not torch.isfinite(times).all()` 成立时抛出 `ValueError`。`src/onescience/modules/evolution/neural_ode.py:44`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.evolution-components`。

- `src/onescience/modules/evolution/neural_ode.py`
- `src/onescience/modules/evolution/nowcastnet.py`
- `src/onescience/modules/evolution/oneevolution.py`

# component_info

从模型表征恢复物理场，或施加守恒恢复修正。

实现入口包括 `GlobalMeanCorrector`, `OneRecovery`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

核对 patch 重排及面积度量，守恒分支用合适的积分量验证。

- `OneRecovery.forward` 调用的对象成员包括 `recovery`。`src/onescience/modules/recovery/onerecovery.py:37`

# input_schema

需要恢复的网格 token 或带约束的物理场。

- `GlobalMeanCorrector.forward` 的形参包括 `field`、`target_mean`、`weights`。`src/onescience/modules/recovery/conservation.py:30`

# output_schema

恢复到原空间布局或经守恒修正的场。

- `GlobalMeanCorrector.forward` 的源码返回分支包括 `values + target - current`、`torch.where(current > 0, values * (target / denominator), target.expand_as(values))`。`src/onescience/modules/recovery/conservation.py:30`
- `OneRecovery.forward` 的源码返回分支包括 `self.recovery(*args, **kwargs)`。`src/onescience/modules/recovery/onerecovery.py:37`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `GlobalMeanCorrector` 的构造或函数参数包括 `nonnegative=False`。`src/onescience/modules/recovery/conservation.py:14`
- `OneRecovery` 的构造或函数参数包括 `style`。`src/onescience/modules/recovery/onerecovery.py:16`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

恢复布局、单位、守恒量及边界应来自同一数据契约。

- `GlobalMeanCorrector.forward` 条件 `field.ndim < 2 or min(field.shape) < 1 or (not field.is_floating_point()) or (not torch.isfinite(field).all())` 成立时抛出 `ValueError`。`src/onescience/modules/recovery/conservation.py:30`
- `GlobalMeanCorrector.forward` 条件 `not torch.isfinite(target).all() or (self.nonnegative and (target < 0).any())` 成立时抛出 `ValueError`。`src/onescience/modules/recovery/conservation.py:30`
- `GlobalMeanCorrector.forward` 条件 `not torch.isfinite(weights).all() or (weights < 0).any()` 成立时抛出 `ValueError`。`src/onescience/modules/recovery/conservation.py:30`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.field-recovery-components`。

- `src/onescience/modules/recovery/conservation.py`
- `src/onescience/modules/recovery/onerecovery.py`

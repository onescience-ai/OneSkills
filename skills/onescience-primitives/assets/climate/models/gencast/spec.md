# architecture_overview

GenCast 以气象图网络做条件概率预报，使用扩散采样获得多个未来成员。

需要集合预报且具备同一时效的驱动变量和目标模板时使用。选型时保留空间标签和时间坐标。

# parameter_scale

网格、采样步数、预报时效及集合成员数影响计算开销。

- `GenCastModel` 的构造或函数参数包括 `task_config`、`architecture_config`、`sampler_config`、`noise_config`、`noise_encoder_config`、`diffs_stddev_by_level`、`mean_by_level`、`stddev_by_level`、`min_by_level`。`src/onescience/models/gencast/gencast.py:165`

# architecture_structure

条件图网络在目标模板定义的预报空间内执行去噪。逐步预测接口处理时序与状态。

# input_schema

时空输入、目标模板和驱动变量，调用层还提供参数、状态与随机键。

- `GenCastModel.predict` 的形参包括 `params`、`state`、`rng`、`inputs`、`targets_template`、`forcings`。`src/onescience/models/gencast/gencast.py:326`
- `GenCastModel.predict_stepwise` `inputs` 中直接读取 `sea_surface_temperature`。`src/onescience/models/gencast/gencast.py:339`

# output_schema

带坐标标签的概率预报成员，逐步接口还返回状态。

- `GenCastModel.predict` 的源码返回分支包括 `self.forward_fn.apply(params, state, rng, inputs, targets_template, forcings)`。`src/onescience/models/gencast/gencast.py:326`
- `GenCastModel.predict_stepwise` 的源码返回分支包括 元组 `(predictions, state)`。`src/onescience/models/gencast/gencast.py:339`

# shape_transformations

以目标模板的坐标和变量组织预测，每个集合成员保持相同天气场标签。

# key_dependencies

相关源码可见外部导入 `haiku`、`jax`、`numpy`、`xarray`。

# common_modification_points

改变变量集合或时间跨度时重建模板和驱动输入。固定随机键可帮助对照实现路径，但评估集合需记录成员组织。

- `GenCastModel.predict` 调用的对象成员包括 `forward_fn.apply`。`src/onescience/models/gencast/gencast.py:326`

# implementation_risks

保留标准化统计、预报驱动字段以及坐标标签。回归得分和集合校准应分别验证。

- `GenCastModel` 构造阶段条件 `self.precision not in ('bfloat16', 'float32')` 成立时抛出 `ValueError`。`src/onescience/models/gencast/gencast.py:165`
- `GenCastModel.predict_stepwise` 条件 `self.precision != 'float32'` 成立时抛出 `ValueError`。`src/onescience/models/gencast/gencast.py:339`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.gencast`。

- `src/onescience/models/gencast/gencast.py`

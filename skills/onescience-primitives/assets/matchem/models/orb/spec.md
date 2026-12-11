# architecture_overview

ORB 势函数以原子图模型做结构能量与力预测，提供预训练加载流程。

`ConservativeForcefieldRegressor` 的成员中，`grad_forces_normalizer` 对应 `ScalarNormalizer`、`grad_stress_normalizer` 对应 `ScalarNormalizer`、`pair_repulsion_fn` 对应 `ZBLBasis`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `load_model_for_inference` 的构造或函数参数包括 `model`、`weights_path`、`device=None`、`precision='float32-high'`、`compile=None`。`src/onescience/models/orb/forcefield/pretrained.py:41`
- `load_model` 的构造或函数参数包括 `model`、`weights_path`、`device=None`、`precision='float32-high'`、`compile=None`、`train=False`、`train_reference_energies=False`、`loss_weights=None`。`src/onescience/models/orb/forcefield/pretrained.py:58`
- `load_model` 的构造或函数参数包括 `model`、`weights_path`、`device=None`、`precision='float32-high'`、`compile=None`、`train=False`、`train_reference_energies=False`、`loss_weights=None`。`src/onescience/models/orb/forcefield/pretrained.py:69`
- `ConservativeForcefieldRegressor` 的构造或函数参数包括 `heads`、`model`、`online_normalisation=True`、`loss_weights=None`、`forces_loss_type='condhuber_0.01'`、`pair_repulsion=False`、`has_stress=True`、`coulomb_module=None`、`expose_experimental_charges=False`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `DirectForcefieldRegressor` 的构造或函数参数包括 `heads`、`model`、`model_requires_grad=True`、`heads_require_grad=None`、`cutoff_layers=None`、`loss_weights=None`、`pair_repulsion=False`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:16`

# architecture_structure

原子图进入直接回归器或保守回归器，各自使用训练版本对应的预测头。

- `ConservativeForcefieldRegressor` 的构造成员包括 `grad_forces_normalizer`（`ScalarNormalizer`）、`grad_stress_normalizer`（`ScalarNormalizer`）、`pair_repulsion_fn`（`ZBLBasis`）。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `DirectForcefieldRegressor` 的构造成员包括 `pair_repulsion_fn`（`ZBLBasis`）。`src/onescience/models/orb/forcefield/models/direct_regressor.py:16`

# input_schema

与权重版本对应的原子图及周期信息。

- `load_model_for_inference` 的形参包括 `model`、`weights_path`、`device`、`precision`、`compile`。`src/onescience/models/orb/forcefield/pretrained.py:41`
- `load_model` 的形参包括 `model`、`weights_path`、`device`、`precision`、`compile`、`train`、`train_reference_energies`、`loss_weights`。`src/onescience/models/orb/forcefield/pretrained.py:58`
- `load_model` 的形参包括 `model`、`weights_path`、`device`、`precision`、`compile`、`train`、`train_reference_energies`、`loss_weights`。`src/onescience/models/orb/forcefield/pretrained.py:69`
- `ConservativeForcefieldRegressor.forward` 的形参包括 `batch`、`compute_forces`、`compute_stress`、`fp64_energy`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`
- `ConservativeForcefieldRegressor.predict` 的形参包括 `batch`、`split`、`compute_forces`、`compute_stress`、`fp64_energy`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:269`
- `DirectForcefieldRegressor.forward` 的形参包括 `batch`、`compute_forces`、`compute_stress`、`fp64_energy`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:118`
- `DirectForcefieldRegressor.predict` 的形参包括 `batch`、`split`、`compute_forces`、`compute_stress`、`fp64_energy`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:166`

# output_schema

模型头定义的图级或节点级力场量，依直接或保守回归实现。

- `load_model_for_inference` 的源码返回分支包括 `load_model(model, weights_path, device, precision=precision, compile=compile, train=False)`。`src/onescience/models/orb/forcefield/pretrained.py:41`
- `ConservativeForcefieldRegressor.forward` 的源码返回分支包括 `out`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`
- `ConservativeForcefieldRegressor.predict` 的源码返回分支包括 `out`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:269`
- `DirectForcefieldRegressor.forward` 的源码返回分支包括 `out`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:118`
- `DirectForcefieldRegressor.predict` 的源码返回分支包括 `output`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:166`

# shape_transformations

图级和节点级量使用原子图的索引及段规约，与输入结构的原子顺序对齐。

- `ConservativeForcefieldRegressor.forward` 中 `out['charges']` 取 `latent_charges.squeeze(-1)`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.models.orb`、`onescience.modules.layer`。

相关组件原语为 `matchem.components.orb-graph-reductions`。

# common_modification_points

改模型权重或 cutoff 时重新核对图构建和输出头。下游按所选实现读取节点或图级量。

- `ConservativeForcefieldRegressor.forward` 调用的对象成员包括 `model`、`heads['latent_charges']`、`heads['latent_spins']`、`pair_repulsion_fn`、`coulomb_module`、`heads[name]`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`
- `DirectForcefieldRegressor.forward` 调用的对象成员包括 `model`、`pair_repulsion_fn`、`_get_raw_repulsion`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:118`

# implementation_risks

权重版本决定预测头、图构建和是否采用保守形式。结构传入前核对周期条件、单位与可用性质。

- `ConservativeForcefieldRegressor` 构造阶段条件 `kwarg not in self._deprecated_kwargs` 成立时抛出 `ValueError`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `ConservativeForcefieldRegressor` 构造阶段条件 `'energy' not in heads` 成立时抛出 `ValueError`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `ConservativeForcefieldRegressor` 构造阶段断言 `'latent_charges' in self.heads`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `ConservativeForcefieldRegressor` 构造阶段断言 `not collisions`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `ConservativeForcefieldRegressor.forward` 断言 `geom.stress_displacement is not None`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`
- `ConservativeForcefieldRegressor.forward` 断言 `geom.rotation_generator is not None`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`
- `ConservativeForcefieldRegressor.forward` 断言 `latent_spins is None`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:174`
- `DirectForcefieldRegressor` 构造阶段条件 `kwarg not in self._deprecated_kwargs` 成立时抛出 `ValueError`。`src/onescience/models/orb/forcefield/models/direct_regressor.py:16`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.orb`。

- `src/onescience/models/orb/forcefield/pretrained.py`
- `src/onescience/models/orb/forcefield/models/conservative_regressor.py`
- `src/onescience/models/orb/forcefield/models/direct_regressor.py`

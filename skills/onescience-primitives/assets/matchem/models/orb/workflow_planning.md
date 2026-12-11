# description

ORB 势函数以原子图模型做结构能量与力预测，提供预训练加载流程。

# when_to_use

原子图已使用对应权重的邻域建法时适用；直接回归器与保守回归器按所需派生量选择。

# inputs

与权重版本对应的原子图及周期信息。

`load_model_for_inference` 的形参包括 `model`、`weights_path`、`device`、`precision`、`compile`。`src/onescience/models/orb/forcefield/pretrained.py:41`

# outputs

模型头定义的图级或节点级力场量，依直接或保守回归实现。

`load_model_for_inference` 的源码返回分支包括 `load_model(model, weights_path, device, precision=precision, compile=compile, train=False)`。`src/onescience/models/orb/forcefield/pretrained.py:41`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先确定权重对应的头与图半径，再用相同构型对照力、能量及单位。
3. 比较同一个构型在不同入口的能量、力及周期映射。保守分支另外核对力与能量变化。

# constraints

权重版本决定预测头、图构建和是否采用保守形式。结构传入前核对周期条件、单位与可用性质。

- `ConservativeForcefieldRegressor` 构造阶段条件 `kwarg not in self._deprecated_kwargs` 成立时抛出 `ValueError`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `ConservativeForcefieldRegressor` 构造阶段条件 `'energy' not in heads` 成立时抛出 `ValueError`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`
- `ConservativeForcefieldRegressor` 构造阶段断言 `'latent_charges' in self.heads`。`src/onescience/models/orb/forcefield/models/conservative_regressor.py:26`

# next_phase_recommendation

改模型权重或 cutoff 时重新核对图构建和输出头。下游按所选实现读取节点或图级量。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`load_model_for_inference` 的形参包括 `model`、`weights_path`、`device`、`precision`、`compile`。`src/onescience/models/orb/forcefield/pretrained.py:41`

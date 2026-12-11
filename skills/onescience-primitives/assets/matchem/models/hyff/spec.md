# architecture_overview

HyFF 将短程局部模型与显式物理项结合，通过配置工厂构建势函数。

研究短程模型叠加显式长程或近程物理项时使用。明确切换项是否适用于当前周期构型。

模型由 factory 中的 build_model 按配置组装。评估时可先固定构型去比较短程与组合势结果，检查显式物理项在周期几何下的贡献，并复核梯度与力的单位。

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `build_model` 的构造或函数参数包括 `config`。`src/onescience/models/hyff/factory.py:21`
- `CustomPotential` 的构造或函数参数包括 `cutoff=6.0`、`max_z=118`、`include_element_offset=True`。`src/onescience/models/hyff/potential.py:14`
- `load_model` 的构造或函数参数包括 `weights`、`device='cpu'`。`src/onescience/models/hyff/weights.py:220`

# architecture_structure

配置工厂选择短程骨干，并将其输出与显式物理项合成。

# input_schema

工厂构建配置，计算阶段接收原子构型及所选周期几何。

- `build_model` `config` 中直接读取 `model_config`。`src/onescience/models/hyff/factory.py:21`
- `load_model` 的形参包括 `weights`、`device`。`src/onescience/models/hyff/weights.py:220`

# output_schema

由短程与物理项合成的势函数结果。

- `build_model` 的源码返回分支包括 `build_flagship(values)`。`src/onescience/models/hyff/factory.py:21`
- `load_model` 的源码返回分支包括 元组 `(model, config)`。`src/onescience/models/hyff/weights.py:220`

# shape_transformations

构型转换到原子和边张量后进入图模型。按配置对原子贡献进行图级规约或派生相应性质。

# key_dependencies

相关源码可见外部导入 `torch`。

# common_modification_points

变更截断和长程几何设置要同时校验邻居列表、晶胞与物理项组合，保留参数版本。

用固定结构比较短程和含物理项的输出，随后检查周期边界与力的数值一致性。

# implementation_risks

针对周期边界核对晶胞、截断和长程求解设置。用能量和力的一致性检查选定配置。

- `build_model` 条件 `config.get('model_id') != 'hyff-v15-pro'` 成立时抛出 `ValueError`。`src/onescience/models/hyff/factory.py:21`
- `build_model` 条件 `config.get('numerical_execution') is not None` 成立时抛出 `ValueError`。`src/onescience/models/hyff/factory.py:21`
- `build_model` 条件 `unknown` 成立时抛出 `ValueError`。`src/onescience/models/hyff/factory.py:21`
- `CustomPotential` 构造阶段条件 `not (math.isfinite(cutoff) and cutoff > 0)` 成立时抛出 `ValueError`。`src/onescience/models/hyff/potential.py:14`
- `load_model` 条件 `set(live) != set(state)` 成立时抛出 `ValueError`。`src/onescience/models/hyff/weights.py:220`
- `load_model` 条件 `value.shape != live[name].shape or value.dtype != live[name].dtype` 成立时抛出 `ValueError`。`src/onescience/models/hyff/weights.py:220`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.hyff`。

- `src/onescience/models/hyff/factory.py`
- `src/onescience/models/hyff/potential.py`
- `src/onescience/models/hyff/weights.py`

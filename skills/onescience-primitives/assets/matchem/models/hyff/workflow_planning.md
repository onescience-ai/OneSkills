# description

HyFF 将短程局部模型与显式物理项结合，通过配置工厂构建势函数。

# when_to_use

研究短程模型叠加显式长程或近程物理项时使用。明确切换项是否适用于当前周期构型。

# inputs

工厂构建配置，计算阶段接收原子构型及所选周期几何。

`build_model` `config` 中直接读取 `model_config`。`src/onescience/models/hyff/factory.py:21`

# outputs

由短程与物理项合成的势函数结果。

`build_model` 的源码返回分支包括 `build_flagship(values)`。`src/onescience/models/hyff/factory.py:21`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 用固定结构比较短程和含物理项的输出，随后检查周期边界与力的数值一致性。
3. 在相同构型上分开对比短程、全模型的能量与力。测试胞边界附近的连续性以及梯度一致性。

# constraints

针对周期边界核对晶胞、截断和长程求解设置。用能量和力的一致性检查选定配置。

- `build_model` 条件 `config.get('model_id') != 'hyff-v15-pro'` 成立时抛出 `ValueError`。`src/onescience/models/hyff/factory.py:21`
- `build_model` 条件 `config.get('numerical_execution') is not None` 成立时抛出 `ValueError`。`src/onescience/models/hyff/factory.py:21`
- `build_model` 条件 `unknown` 成立时抛出 `ValueError`。`src/onescience/models/hyff/factory.py:21`

# next_phase_recommendation

变更截断和长程几何设置要同时校验邻居列表、晶胞与物理项组合，保留参数版本。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`build_model` `config` 中直接读取 `model_config`。`src/onescience/models/hyff/factory.py:21`

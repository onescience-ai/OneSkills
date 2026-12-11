# architecture_overview

TACE 提供 Cartesian 张量和 e3nn 两条等变势函数实现，并有统一 TensorModel 接口。

`cartTACE` 的成员中，`target_irreps` 对应 `co3.Irreps(target_irreps).regroup`、`representation` 对应 `Representation`、`energy_readouts` 对应 `build_scalar_readout`、`atomic_energy_layer` 对应 `OneHotToAtomicEnergy`、`scale_shift` 对应 `ScaleShift.build_from_config`。`src/onescience/models/tace/architectures/cartesian.py:27`

# parameter_scale

各架构构造器规定层数、表示阶数、通道数及截断。

- `cartTACE` 的构造或函数参数包括 `num_layers`、`num_channel`、`cutoff`、`node_embedding`、`edge_embedding`、`scale_shift`、`universal_embedding`、`layer_norm={}`、`normalizer={}`。`src/onescience/models/tace/architectures/cartesian.py:27`
- `e3nnTACE` 的构造或函数参数包括 `num_layers`、`num_channel`、`cutoff`、`node_embedding`、`edge_embedding`、`scale_shift`、`universal_embedding`、`layer_norm={}`、`normalizer={}`。`src/onescience/models/tace/architectures/e3nn.py:28`
- `TensorModel` 的构造或函数参数包括 `readout_fn`。`src/onescience/models/tace/wrappers.py:23`

# architecture_structure

Cartesian 或 e3nn 后端沿原子图更新张量分阶表征，TensorModel 按配置读出任务属性。

- `cartTACE` 的构造成员包括 `target_irreps`（`co3.Irreps(target_irreps).regroup`）、`representation`（`Representation`）、`energy_readouts`（`build_scalar_readout`）、`atomic_energy_layer`（`OneHotToAtomicEnergy`）、`scale_shift`（`ScaleShift.build_from_config`）、`uie_readout`（`Linear`）、`zbl`（`ZBLBasis`）。`src/onescience/models/tace/architectures/cartesian.py:27`
- `e3nnTACE` 的构造成员包括 `target_irreps`（`o3.Irreps(target_irreps).sort().irreps.simplify`）、`representation`（`Representation`）、`energy_readouts`（`build_scalar_readout`）、`atomic_energy_layer`（`OneHotToAtomicEnergy`）、`scale_shift`（`ScaleShift.build_from_config`）、`uie_readout`（`e3nnLinear`）、`zbl`（`ZBLBasis`）。`src/onescience/models/tace/architectures/e3nn.py:28`

# input_schema

原子图及 data 字典，依表示后端和物理项配置提供相应几何。

- `cartTACE.forward` 的形参包括 `data`、`graph`。`src/onescience/models/tace/architectures/cartesian.py:665`
- `e3nnTACE.forward` 的形参包括 `data`、`graph`。`src/onescience/models/tace/architectures/e3nn.py:694`
- `TensorModel.forward` 的形参包括 `data`。`src/onescience/models/tace/wrappers.py:32`

# output_schema

由目标属性及读出配置决定的字典。

- `cartTACE.forward` 的源码返回分支包括 `self.readout_fn(data, graph, rep) | rep`。`src/onescience/models/tace/architectures/cartesian.py:665`
- `e3nnTACE.forward` 的源码返回分支包括 `self.readout_fn(data, graph, rep) | rep`。`src/onescience/models/tace/architectures/e3nn.py:694`
- `TensorModel.forward` 的源码返回分支包括 `OUT`。`src/onescience/models/tace/wrappers.py:32`

主干的返回值将 readout 字典与 representation 字典合并。TensorModel 负责图准备和所配置的一、二阶导数，使用时以其返回字段区分基础量和派生量。

# shape_transformations

原子和边侧的张量组织随后端变化，输出按目标属性键读取并分别检查维度。

# key_dependencies

相关源码可见外部导入 `e3nn`、`torch`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.modules.layer`、`onescience.utils.tace`。

相关组件原语为 `matchem.components.tace-equivariant-layers`。

# common_modification_points

变更阶数和目标属性前同步核对表示配置和读出。当前两模型构造器均要求目标属性含 energy。

- `cartTACE.forward` 调用的对象成员包括 `representation`、`readout_fn`。`src/onescience/models/tace/architectures/cartesian.py:665`
- `e3nnTACE.forward` 调用的对象成员包括 `representation`、`readout_fn`。`src/onescience/models/tace/architectures/e3nn.py:694`
- `TensorModel.forward` 调用的对象成员包括 `prepare_graph`、`readout_fn`、`first_derivative_fn`、`second_derivative_fn`。`src/onescience/models/tace/wrappers.py:32`

# implementation_risks

表示基、角动量截断、物种映射与权重必须一致。采用显式长程或自洽项时单独验证相应性质。

- `cartTACE` 构造阶段条件 `'energy' not in self.target_property` 成立时抛出 `ValueError`。`src/onescience/models/tace/architectures/cartesian.py:27`
- `cartTACE` 构造阶段断言 `self.use_alllayer == False`。`src/onescience/models/tace/architectures/cartesian.py:27`
- `e3nnTACE` 构造阶段条件 `'energy' not in self.target_property` 成立时抛出 `ValueError`。`src/onescience/models/tace/architectures/e3nn.py:28`
- `e3nnTACE` 构造阶段断言 `self.use_alllayer == False`。`src/onescience/models/tace/architectures/e3nn.py:28`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.tace`。

- `src/onescience/models/tace/architectures/cartesian.py`
- `src/onescience/models/tace/architectures/e3nn.py`
- `src/onescience/models/tace/wrappers.py`

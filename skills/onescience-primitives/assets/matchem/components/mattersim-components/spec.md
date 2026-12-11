# component_info

MatterSim 使用图嵌入、径向与角向层、图交互以及效应缩放。

实现入口包括 `ThreeDInteraction`, `AtomLayer`, `EdgeLayer`, `e3nn_basias`, `BesselBasis`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

依次核对物种外推、图索引与缩放参数，使用同一配置比较图级结果。

- `ThreeDInteraction.forward` 调用的对象成员包括 `atom_mlp`、`edge_gate_mlp`。`src/onescience/modules/block/mattersim_block.py:58`
- `AtomLayer.forward` 调用的对象成员包括 `gated_mlp`、`edge_layer`。`src/onescience/modules/block/mattersim_block.py:127`
- `EdgeLayer.forward` 调用的对象成员包括 `gated_mlp`、`edge_layer`。`src/onescience/modules/block/mattersim_block.py:169`
- `AtomScaling.forward` 调用的对象成员包括 `transform`。`src/onescience/modules/func_utils/mattersim_scaling.py:186`
- `LinearLayer.forward` 调用的对象成员包括 `linear`。`src/onescience/modules/layer/mattersim_layer.py:17`
- `SigmoidLayer.forward` 调用的对象成员包括 `sigmoid`、`linear`。`src/onescience/modules/layer/mattersim_layer.py:32`
- `SwishLayer.forward` 调用的对象成员包括 `linear`、`sigmoid`。`src/onescience/modules/layer/mattersim_layer.py:50`

# input_schema

周期邻域图、原子或边特征和径向角向信息。

- `ThreeDInteraction.forward` 的形参包括 `edge_attr`、`three_basis`、`atom_attr`、`edge_index`、`three_body_index`、`edge_length`、`num_edges`、`num_triple_ij`、`total_num_bonds`、`three_body_edge_map`。`src/onescience/modules/block/mattersim_block.py:58`
- `AtomLayer.forward` 的形参包括 `atom_attr`、`edge_attr`、`edge_index`、`edge_attr_prime`、`num_atoms`。`src/onescience/modules/block/mattersim_block.py:127`
- `EdgeLayer.forward` 的形参包括 `atom_attr`、`edge_attr`、`edge_index`、`edge_attr_prime`。`src/onescience/modules/block/mattersim_block.py:169`
- `e3nn_basias.forward` 的形参包括 `x`。`src/onescience/modules/embedding/mattersim_embedding.py:32`
- `BesselBasis.forward` 的形参包括 `x`。`src/onescience/modules/embedding/mattersim_embedding.py:78`
- `SmoothBesselBasis.forward` 的形参包括 `x`。`src/onescience/modules/embedding/mattersim_embedding.py:146`
- `compile_mode` 的形参包括 `mode`。`src/onescience/modules/func_utils/mattersim_jit.py:25`
- `get_compile_mode` 的形参包括 `mod`。`src/onescience/modules/func_utils/mattersim_jit.py:48`
- `compile` 的形参包括 `mod`、`n_trace_checks`、`script_options`、`trace_options`、`in_place`。`src/onescience/modules/func_utils/mattersim_jit.py:70`

# output_schema

嵌入、交互更新、标准化或回归结果。

- `ThreeDInteraction.forward` 的源码返回分支包括 `edge_attr_prime`。`src/onescience/modules/block/mattersim_block.py:58`
- `AtomLayer.forward` 的源码返回分支包括 `atom_attr_prime + atom_attr`。`src/onescience/modules/block/mattersim_block.py:127`
- `EdgeLayer.forward` 的源码返回分支包括 `edge_attr_prime + edge_attr`。`src/onescience/modules/block/mattersim_block.py:169`
- `BesselBasis.forward` 的源码返回分支包括 `self.prefactor * (numerator / x.unsqueeze(-1))`。`src/onescience/modules/embedding/mattersim_embedding.py:78`
- `SmoothBesselBasis.forward` 的源码返回分支包括 `torch.transpose(torch.stack(gn), 1, 0)`。`src/onescience/modules/embedding/mattersim_embedding.py:146`
- `compile_mode` 的源码返回分支包括 `decorator`。`src/onescience/modules/func_utils/mattersim_jit.py:25`
- `get_compile_mode` 的源码返回分支包括 `mode`。`src/onescience/modules/func_utils/mattersim_jit.py:48`
- `compile` 的源码返回分支包括 `mod`。`src/onescience/modules/func_utils/mattersim_jit.py:70`
- `NormalizedDotProduct.__call__` 的源码返回分支包括 元组 `(K, np.empty((X.shape[0], X.shape[0], 0)))`、`K`。`src/onescience/modules/func_utils/mattersim_regressor.py:138`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `ThreeDInteraction` 的构造或函数参数包括 `cutoff`、`spherecal_dim`、`threebody_cutoff`、`max_n`、`max_l`、`units`。`src/onescience/modules/block/mattersim_block.py:32`
- `AtomLayer` 的构造或函数参数包括 `atom_attr_dim`、`edge_attr_dim`、`spherecal_dim`。`src/onescience/modules/block/mattersim_block.py:107`
- `e3nn_basias` 的构造或函数参数包括 `r_max`、`r_min=None`、`e3nn_basis_name='gaussian'`、`num_basis=8`。`src/onescience/modules/embedding/mattersim_embedding.py:18`
- `BesselBasis` 的构造或函数参数包括 `r_max`、`num_basis=8`、`trainable=True`。`src/onescience/modules/embedding/mattersim_embedding.py:46`
- `SmoothBesselBasis` 的构造或函数参数包括 `r_max`、`max_n=10`。`src/onescience/modules/embedding/mattersim_embedding.py:95`
- `compile_mode` 的构造或函数参数包括 `mode`。`src/onescience/modules/func_utils/mattersim_jit.py:25`
- `get_compile_mode` 的构造或函数参数包括 `mod`。`src/onescience/modules/func_utils/mattersim_jit.py:48`
- `compile` 的构造或函数参数包括 `mod`、`n_trace_checks=1`、`script_options=None`、`trace_options=None`、`in_place=True`。`src/onescience/modules/func_utils/mattersim_jit.py:70`
- `NormalizedDotProduct` 的构造或函数参数包括 `diagonal_elements`。`src/onescience/modules/func_utils/mattersim_regressor.py:127`
- `solver` 的构造或函数参数包括 `X`、`y`、`regressor='NormalizedGaussianProcess'`。`src/onescience/modules/func_utils/mattersim_regressor.py:15`

# key_dependencies

相关源码可见外部导入 `ase`、`e3nn`、`numpy`、`opt_einsum_fx`、`sklearn`、`torch`、`torch_runstats`。

OneScience 内部导入包括 `onescience.modules.func_utils`、`onescience.modules.layer`。

# usage_and_risks

验证原子图约定、权重内部标准化和输出单位。

- `compile_mode` 条件 `mode not in _VALID_MODES` 成立时抛出 `ValueError`。`src/onescience/modules/func_utils/mattersim_jit.py:25`
- `get_compile_mode` 断言 `mode in _VALID_MODES`。`src/onescience/modules/func_utils/mattersim_jit.py:48`
- `compile` 条件 `mode == 'unsupported'` 成立时抛出 `NotImplementedError`。`src/onescience/modules/func_utils/mattersim_jit.py:70`
- `compile` 断言 `n_trace_checks >= 1`。`src/onescience/modules/func_utils/mattersim_jit.py:70`
- `compile` 断言 `len(check_inputs) >= 1`。`src/onescience/modules/func_utils/mattersim_jit.py:70`
- `NormalizedDotProduct.__call__` 条件 `eval_gradient` 成立时抛出 `ValueError`。`src/onescience/modules/func_utils/mattersim_regressor.py:138`
- `AtomScaling` 构造阶段断言 `num_atoms.size()[0] == total_energy.size()[0]`。`src/onescience/modules/func_utils/mattersim_scaling.py:24`
- `AtomScaling` 构造阶段断言 `forces.size()[0] == atomic_numbers.size()[0]`。`src/onescience/modules/func_utils/mattersim_scaling.py:24`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.mattersim-components`。

- `src/onescience/modules/block/mattersim_block.py`
- `src/onescience/modules/embedding/mattersim_embedding.py`
- `src/onescience/modules/func_utils/mattersim_jit.py`
- `src/onescience/modules/func_utils/mattersim_regressor.py`
- `src/onescience/modules/func_utils/mattersim_scaling.py`
- `src/onescience/modules/layer/mattersim_layer.py`

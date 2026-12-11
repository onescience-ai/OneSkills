# architecture_overview

MatterSim 用 M3Gnet 从周期原子图预测势能相关量，并提供势函数封装。

`M3Gnet` 的成员中，`rbf` 对应 `SmoothBesselBasis`、`sbf` 对应 `SphericalBasisLayer`、`edge_encoder` 对应 `MLP`、`graph_conv` 对应 `nn.ModuleList`、`final` 对应 `GatedMLP`。`src/onescience/models/mattersim/mattersim.py:20`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `M3Gnet` 的构造或函数参数包括 `cutoff=5.0`、`threebody_cutoff=4.0`、`num_blocks=4`、`units=128`、`max_l=4`、`max_n=4`、`device='cuda' if torch.cuda.is_available() else 'cpu'`、`max_z=94`。`src/onescience/models/mattersim/mattersim.py:20`
- `resolve_checkpoint` 的构造或函数参数包括 `checkpoint=None`。`src/onescience/models/mattersim/adapter.py:11`
- `load_potential` 的构造或函数参数包括 `checkpoint=None`、`device=None`、`load_training_state=False`。`src/onescience/models/mattersim/adapter.py:34`
- `load_calculator` 的构造或函数参数包括 `checkpoint=None`、`device=None`。`src/onescience/models/mattersim/adapter.py:51`

# architecture_structure

M3Gnet 在图上交换原子与边消息，势函数封装选择所需输出。

- `M3Gnet` 的构造成员包括 `rbf`（`SmoothBesselBasis`）、`sbf`（`SphericalBasisLayer`）、`edge_encoder`（`MLP`）、`graph_conv`（`nn.ModuleList`）、`final`（`GatedMLP`）、`atom_embedding`（`MLP`）、`normalizer`（`AtomScaling`）。`src/onescience/models/mattersim/mattersim.py:20`

# input_schema

包含物种、位置和邻接相关字段的周期原子图。

- `M3Gnet.forward` `input` 中直接读取 `atom_pos`、`cell`、`pbc_offsets`、`atom_attr`、`edge_index`、`three_body_indices`、`num_bonds`、`num_triple_ij`、`num_atoms`、`num_graphs`、`batch`、`num_three_body`。`src/onescience/models/mattersim/mattersim.py:71`
- `resolve_checkpoint` 的形参包括 `checkpoint`。`src/onescience/models/mattersim/adapter.py:11`
- `load_potential` 的形参包括 `checkpoint`、`device`、`load_training_state`。`src/onescience/models/mattersim/adapter.py:34`
- `load_calculator` 的形参包括 `checkpoint`、`device`。`src/onescience/models/mattersim/adapter.py:51`

# output_schema

原子图势能以及封装接口请求的派生性质。

- `M3Gnet.forward` 的源码返回分支包括 `energies`。`src/onescience/models/mattersim/mattersim.py:71`
- `resolve_checkpoint` 的源码返回分支包括 `str(Path(checkpoint).expanduser())`、`str(shared_checkpoint)`、`DEFAULT_CHECKPOINT`。`src/onescience/models/mattersim/adapter.py:11`
- `load_calculator` 的源码返回分支包括 `MatterSimCalculator.from_checkpoint(resolve_checkpoint(checkpoint), device=_device(device), **kwargs)`。`src/onescience/models/mattersim/adapter.py:51`

# shape_transformations

网络沿原子和边更新特征，图级和原子级预测使用相应输出语义。

- `M3Gnet.forward` 中 `bond_index_bias` 取 `torch.repeat_interleave(cumsum, input['num_three_body'], dim=0).unsqueeze(-1)`，`triple_edge_length` 取 `rik.view(-1)`，`edge_length` 取 `edge_length.unsqueeze(-1)`，`energies_i` 取 `self.final(atom_attr).view(-1)`。`src/onescience/models/mattersim/mattersim.py:71`

# key_dependencies

相关源码可见外部导入 `torch`、`torch_runstats`。

OneScience 内部导入包括 `onescience.modules.block`、`onescience.modules.embedding`、`onescience.modules.func_utils`、`onescience.modules.layer`。

相关组件原语为 `matchem.components.mattersim-components`。

# common_modification_points

更换图构建或元素表需要对照权重输入。检查预测的应力和力是否来自所选封装入口。

- `M3Gnet.forward` 调用的对象成员包括 `atom_embedding`、`one_hot_atoms`、`rbf`、`edge_encoder`、`sbf`、`final`、`normalizer`。`src/onescience/models/mattersim/mattersim.py:71`

# implementation_risks

保持原子图转换、元素表、截断和单位与权重一致。分别核对能量、力与应力是否可用。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.mattersim`。

- `src/onescience/models/mattersim/mattersim.py`
- `src/onescience/models/mattersim/adapter.py`

# component_info

球谐或群等变操作、对称收缩与晶体约束组件。

实现入口包括 `CrystalSymmetryConstraint`, `GroupEquivariantConv2d`, `GroupEquivariantConv3d`, `SymmetricContraction`, `Contraction`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先核对阶数和宇称，用变换前后一对相同构型检查等变性。

- `CrystalSymmetryConstraint.forward` 调用的对象成员包括 `expand_positions`、`project_lattice`。`src/onescience/modules/equivariant/crystal_symmetry.py:125`
- `GroupEquivariantConv2d.forward` 调用的对象成员包括 `get_weight`。`src/onescience/modules/equivariant/group_conv.py:166`
- `GroupEquivariantConv3d.forward` 调用的对象成员包括 `get_weight`。`src/onescience/modules/equivariant/group_conv.py:317`
- `Contraction.forward` 调用的对象成员包括 `graph_opt_main`、`U_tensors`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:210`
- `CueqConvFusionWrapper.forward` 调用的对象成员包括 `conv_tp`。`src/onescience/modules/equivariant/mace_wrapper_ops.py:98`
- `OneEquivariant.forward` 调用的对象成员包括 `equivariant_layer`。`src/onescience/modules/equivariant/oneequivariant.py:32`

# input_schema

邻域原子特征、表示基及几何约束信息，随组件选择变化。

- `CrystalSymmetryConstraint.forward` 的形参包括 `representatives`、`lattice`。`src/onescience/modules/equivariant/crystal_symmetry.py:125`
- `GroupEquivariantConv2d.forward` 的形参包括 `x`。`src/onescience/modules/equivariant/group_conv.py:166`
- `GroupEquivariantConv3d.forward` 的形参包括 `x`。`src/onescience/modules/equivariant/group_conv.py:317`
- `SymmetricContraction.forward` 的形参包括 `x`、`y`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:79`
- `Contraction.forward` 的形参包括 `x`、`y`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:210`
- `CueqConvFusionWrapper.forward` 的形参包括 `node_feats`、`edge_attrs`、`tp_weights`、`edge_index`。`src/onescience/modules/equivariant/mace_wrapper_ops.py:98`

# output_schema

按表示分块的等变特征或满足约束的结构变量。

- `CrystalSymmetryConstraint.forward` 的源码返回分支包括 元组 `(self.expand_positions(representatives), self.project_lattice(lattice))`。`src/onescience/modules/equivariant/crystal_symmetry.py:125`
- `GroupEquivariantConv2d.forward` 的源码返回分支包括 `F.conv2d(input=x, weight=self.weights, bias=self.bias)`。`src/onescience/modules/equivariant/group_conv.py:166`
- `GroupEquivariantConv3d.forward` 的源码返回分支包括 `F.conv3d(input=x, weight=self.weights, bias=self.bias)`。`src/onescience/modules/equivariant/group_conv.py:317`
- `SymmetricContraction.forward` 的源码返回分支包括 `torch.cat(outs, dim=-1)`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:79`
- `Contraction.forward` 的源码返回分支包括 `out.view(out.shape[0], -1)`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:210`
- `CueqConvFusionWrapper.forward` 的源码返回分支包括 `self.conv_tp([tp_weights, node_feats, edge_attrs], {1: sender}, {0: node_feats}, {0: receiver})[0]`。`src/onescience/modules/equivariant/mace_wrapper_ops.py:98`
- `OneEquivariant.forward` 的源码返回分支包括 `self.equivariant_layer(*args, **kwargs)`。`src/onescience/modules/equivariant/oneequivariant.py:32`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `CrystalSymmetryConstraint` 的构造或函数参数包括 `site_rotations`、`site_translations`、`site_index`、`point_group_rotations`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `GroupEquivariantConv2d` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size`、`first_layer=False`、`last_layer=False`、`bias=True`、`spectral=False`、`Hermitian=False`、`reflection=False`。`src/onescience/modules/equivariant/group_conv.py:7`
- `GroupEquivariantConv3d` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size`、`first_layer=False`、`last_layer=False`、`bias=True`、`reflection=False`。`src/onescience/modules/equivariant/group_conv.py:171`
- `SymmetricContraction` 的构造或函数参数包括 `irreps_in`、`irreps_out`、`irrep_normalization='component'`、`path_normalization='element'`、`correlation`、`internal_weights=None`、`shared_weights=None`、`num_elements=None`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:22`
- `Contraction` 的构造或函数参数包括 `irreps_in`、`irrep_out`、`correlation`、`internal_weights=True`、`num_elements=None`、`weights=None`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:85`
- `CueqConvFusionWrapper` 的构造或函数参数包括 `conv_tp`。`src/onescience/modules/equivariant/mace_wrapper_ops.py:83`
- `OneEquivariant` 的构造或函数参数包括 `style`。`src/onescience/modules/equivariant/oneequivariant.py:17`

# key_dependencies

相关源码可见外部导入 `e3nn`、`opt_einsum_fx`、`torch`。

OneScience 内部导入包括 `onescience.modules._lazy`、`onescience.modules.equivariant`、`onescience.utils.mace`。

# usage_and_risks

核对表示基、阶数、宇称及周期晶胞约定。

- `CrystalSymmetryConstraint` 构造阶段条件 `site_rotations.ndim != 3 or site_rotations.shape[1:] != (3, 3) or (not site_rotations.shape[0])` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `CrystalSymmetryConstraint` 构造阶段条件 `site_translations.shape != (n_atoms, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `CrystalSymmetryConstraint` 构造阶段条件 `site_index.shape != (n_atoms,) or site_index.dtype != torch.long` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `CrystalSymmetryConstraint` 构造阶段条件 `point_group_rotations.ndim != 3 or point_group_rotations.shape[1:] != (3, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `GroupEquivariantConv2d` 构造阶段断言 `kernel_size % 2 == 1`。`src/onescience/modules/equivariant/group_conv.py:7`
- `GroupEquivariantConv3d` 构造阶段断言 `all((k % 2 == 1 for k in self.kernel_size))`。`src/onescience/modules/equivariant/group_conv.py:171`
- `SymmetricContraction` 构造阶段断言 `irrep_normalization in ['component', 'norm', 'none']`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:22`
- `SymmetricContraction` 构造阶段断言 `path_normalization in ['element', 'path', 'none']`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:22`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.equivariant-components`。

- `src/onescience/modules/equivariant/crystal_symmetry.py`
- `src/onescience/modules/equivariant/group_conv.py`
- `src/onescience/modules/equivariant/mace_symmetric_contraction.py`
- `src/onescience/modules/equivariant/mace_wrapper_ops.py`
- `src/onescience/modules/equivariant/oneequivariant.py`

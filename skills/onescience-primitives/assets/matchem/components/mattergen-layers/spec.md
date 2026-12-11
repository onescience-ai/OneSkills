# component_info

晶体去噪器的基展开、径向嵌入和原子特征交互层。

实现入口包括 `AtomUpdateBlock`, `OutputBlock`, `Dense`, `ScaledSiLU`, `SiQU`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先确认晶胞、周期偏移和径向截断，再检查同一结构的周期等价表示。

- `AtomUpdateBlock.forward` 调用的对象成员包括 `dense_rbf`、`scale_sum`。`src/onescience/modules/layer/mattergen/atom_update_block.py:63`
- `OutputBlock.forward` 调用的对象成员包括 `dense_rbf`、`scale_sum`、`out_energy`、`dense_rbf_F`、`scale_rbf_F`、`out_forces`。`src/onescience/modules/layer/mattergen/atom_update_block.py:162`
- `Dense.forward` 调用的对象成员包括 `linear`、`_activation`。`src/onescience/modules/layer/mattergen/base_layers.py:59`
- `ScaledSiLU.forward` 调用的对象成员包括 `_activation`。`src/onescience/modules/layer/mattergen/base_layers.py:71`
- `SiQU.forward` 调用的对象成员包括 `_activation`。`src/onescience/modules/layer/mattergen/base_layers.py:80`
- `AtomEmbedding.forward` 调用的对象成员包括 `embeddings`。`src/onescience/modules/layer/mattergen/embedding_block.py:42`
- `EdgeEmbedding.forward` 调用的对象成员包括 `dense`。`src/onescience/modules/layer/mattergen/embedding_block.py:76`

# input_schema

周期原子图、相对位移和所需径向或角向特征。

- `AtomUpdateBlock.forward` 的形参包括 `h`、`m`、`rbf`、`id_j`。`src/onescience/modules/layer/mattergen/atom_update_block.py:63`
- `OutputBlock.forward` 的形参包括 `h`、`m`、`rbf`、`id_j`。`src/onescience/modules/layer/mattergen/atom_update_block.py:162`
- `Dense.forward` 的形参包括 `x`。`src/onescience/modules/layer/mattergen/base_layers.py:59`
- `ScaledSiLU.forward` 的形参包括 `x`。`src/onescience/modules/layer/mattergen/base_layers.py:71`
- `SiQU.forward` 的形参包括 `x`。`src/onescience/modules/layer/mattergen/base_layers.py:80`
- `Jn` 的形参包括 `r`、`n`。`src/onescience/modules/layer/mattergen/basis_utils.py:16`
- `Jn_zeros` 的形参包括 `n`、`k`。`src/onescience/modules/layer/mattergen/basis_utils.py:23`
- `spherical_bessel_formulas` 的形参包括 `n`。`src/onescience/modules/layer/mattergen/basis_utils.py:41`
- `EfficientInteractionDownProjection.forward` 的形参包括 `rbf`、`sph`、`id_ca`、`id_ragged_idx`。`src/onescience/modules/layer/mattergen/efficient.py:48`

# output_schema

原子、边或邻域消息的中间表征。

- `AtomUpdateBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/mattergen/atom_update_block.py:63`
- `OutputBlock.forward` 的源码返回分支包括 元组 `(x_E, x_F)`。`src/onescience/modules/layer/mattergen/atom_update_block.py:162`
- `Dense.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/mattergen/base_layers.py:59`
- `ScaledSiLU.forward` 的源码返回分支包括 `self._activation(x) * self.scale_factor`。`src/onescience/modules/layer/mattergen/base_layers.py:71`
- `SiQU.forward` 的源码返回分支包括 `x * self._activation(x)`。`src/onescience/modules/layer/mattergen/base_layers.py:80`
- `Jn` 的源码返回分支包括 `sp.spherical_jn(n, r)`。`src/onescience/modules/layer/mattergen/basis_utils.py:16`
- `Jn_zeros` 的源码返回分支包括 `zerosj`。`src/onescience/modules/layer/mattergen/basis_utils.py:23`
- `spherical_bessel_formulas` 的源码返回分支包括 `j`。`src/onescience/modules/layer/mattergen/basis_utils.py:41`
- `EfficientInteractionDownProjection.forward` 的源码返回分支包括 元组 `(rbf_W1, sph2)`。`src/onescience/modules/layer/mattergen/efficient.py:48`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `AtomUpdateBlock` 的构造或函数参数包括 `emb_size_atom`、`emb_size_edge`、`emb_size_rbf`、`activation=None`、`scale_file=None`、`nHidden`、`name='atom_update'`。`src/onescience/modules/layer/mattergen/atom_update_block.py:18`
- `OutputBlock` 的构造或函数参数包括 `emb_size_atom`、`emb_size_edge`、`emb_size_rbf`、`activation=None`、`scale_file=None`、`nHidden`、`num_targets`、`direct_forces=True`、`output_init='HeOrthogonal'`。`src/onescience/modules/layer/mattergen/atom_update_block.py:87`
- `Dense` 的构造或函数参数包括 `in_features`、`out_features`、`activation=None`、`bias=False`。`src/onescience/modules/layer/mattergen/base_layers.py:17`
- `Jn` 的构造或函数参数包括 `r`、`n`。`src/onescience/modules/layer/mattergen/basis_utils.py:16`
- `Jn_zeros` 的构造或函数参数包括 `n`、`k`。`src/onescience/modules/layer/mattergen/basis_utils.py:23`
- `spherical_bessel_formulas` 的构造或函数参数包括 `n`。`src/onescience/modules/layer/mattergen/basis_utils.py:41`
- `EfficientInteractionDownProjection` 的构造或函数参数包括 `emb_size_interm`、`num_spherical`、`num_radial`。`src/onescience/modules/layer/mattergen/efficient.py:15`
- `EfficientInteractionBilinear` 的构造或函数参数包括 `emb_size`、`emb_size_interm`、`units_out`。`src/onescience/modules/layer/mattergen/efficient.py:91`
- `AtomEmbedding` 的构造或函数参数包括 `emb_size`、`with_mask_type=False`。`src/onescience/modules/layer/mattergen/embedding_block.py:23`
- `EdgeEmbedding` 的构造或函数参数包括 `atom_features`、`edge_features`、`out_features`、`activation=None`。`src/onescience/modules/layer/mattergen/embedding_block.py:53`

# key_dependencies

相关源码可见外部导入 `numpy`、`scipy`、`sympy`、`torch`、`torch_geometric`、`torch_scatter`。

OneScience 内部导入包括 `onescience.models.mattergen`、`onescience.modules.layer`。

# usage_and_risks

保持周期偏移、晶胞和特征截断与模型匹配。

- `OutputBlock` 构造阶段断言 `isinstance(output_init, str)`。`src/onescience/modules/layer/mattergen/atom_update_block.py:87`
- `PolynomialEnvelope` 构造阶段断言 `exponent > 0`。`src/onescience/modules/layer/mattergen/radial_basis.py:16`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.mattergen-layers`。

- `src/onescience/modules/layer/mattergen/atom_update_block.py`
- `src/onescience/modules/layer/mattergen/base_layers.py`
- `src/onescience/modules/layer/mattergen/basis_utils.py`
- `src/onescience/modules/layer/mattergen/efficient.py`
- `src/onescience/modules/layer/mattergen/embedding_block.py`
- `src/onescience/modules/layer/mattergen/interaction_block.py`
- `src/onescience/modules/layer/mattergen/radial_basis.py`
- `src/onescience/modules/layer/mattergen/scaling.py`
- `src/onescience/modules/layer/mattergen/spherical_basis.py`

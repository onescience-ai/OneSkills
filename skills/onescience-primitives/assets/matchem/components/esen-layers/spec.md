# component_info

eSEN 的 SO(3) 表示、径向/角向特征和局部等变算子。

实现入口包括 `resolve_esen_jd_path`, `init_edge_rot_mat`, `wigner_D`, `rotation_to_wigner`, `Edgewise`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

重点核对表示阶数、旋转约定和图边索引，同一模型配置下验证局部算子。

- `Edgewise.forward` 调用的对象成员包括 `so2_conv_1`、`act`、`so2_conv_2`、`envelope`。`src/onescience/modules/layer/esen/esen_block.py:92`
- `SpectralAtomwise.forward` 调用的对象成员包括 `scalar_mlp`、`so3_linear_1`、`act`、`so3_linear_2`。`src/onescience/modules/layer/esen/esen_block.py:170`
- `GridAtomwise.forward` 调用的对象成员包括 `SO3_grid['lmax_lmax'].to_grid`、`grid_mlp`、`SO3_grid['lmax_lmax'].from_grid`。`src/onescience/modules/layer/esen/esen_block.py:201`
- `GateActivation.forward` 调用的对象成员包括 `gate_act`、`scalar_act`。`src/onescience/modules/layer/esen/nn/activation.py:39`
- `S2Activation.forward` 调用的对象成员包括 `SO3_grid['lmax_mmax'].get_to_grid_mat`、`SO3_grid['lmax_mmax'].get_from_grid_mat`、`act`。`src/onescience/modules/layer/esen/nn/activation.py:74`
- `SeparableS2Activation.forward` 调用的对象成员包括 `scalar_act`、`s2_act`。`src/onescience/modules/layer/esen/nn/activation.py:90`
- `EdgeDegreeEmbedding.forward` 调用的对象成员包括 `rad_func`、`envelope`。`src/onescience/modules/layer/esen/nn/embedding.py:79`

# input_schema

等变原子特征，以及按具体层提供的图拓扑、相对位移或径向基。

- `resolve_esen_jd_path` 的形参包括 `jd_path`。`src/onescience/modules/func_utils/esen_path_utils.py:11`
- `init_edge_rot_mat` 的形参包括 `edge_distance_vec`、`rot_clip`。`src/onescience/modules/layer/esen/common/rotation.py:19`
- `wigner_D` 的形参包括 `lv`、`alpha`、`beta`、`gamma`、`_Jd`。`src/onescience/modules/layer/esen/common/rotation.py:82`
- `rotation_to_wigner` 的形参包括 `edge_rot_mat`、`start_lmax`、`end_lmax`、`Jd`、`rot_clip`。`src/onescience/modules/layer/esen/common/rotation.py:121`
- `Edgewise.forward` 的形参包括 `x`、`x_edge`、`edge_distance`、`edge_index`、`wigner`、`wigner_inv`、`node_offset`。`src/onescience/modules/layer/esen/esen_block.py:92`
- `SpectralAtomwise.forward` 的形参包括 `x`。`src/onescience/modules/layer/esen/esen_block.py:170`
- `GridAtomwise.forward` 的形参包括 `x`。`src/onescience/modules/layer/esen/esen_block.py:201`
- `GateActivation.forward` 的形参包括 `gating_scalars`、`input_tensors`。`src/onescience/modules/layer/esen/nn/activation.py:39`
- `S2Activation.forward` 的形参包括 `inputs`。`src/onescience/modules/layer/esen/nn/activation.py:74`

# output_schema

更新后的等变表征或分阶张量。

- `resolve_esen_jd_path` 的源码返回分支包括 `str(path)`、`resolve_jd_path()`。`src/onescience/modules/func_utils/esen_path_utils.py:11`
- `init_edge_rot_mat` 的源码返回分支包括 `edge_rot_mat`、`edge_rot_mat.detach()`。`src/onescience/modules/layer/esen/common/rotation.py:19`
- `wigner_D` 的源码返回分支包括 `Xa @ J @ Xb @ J @ Xc`。`src/onescience/modules/layer/esen/common/rotation.py:82`
- `rotation_to_wigner` 的源码返回分支包括 `wigner`、`wigner.detach()`。`src/onescience/modules/layer/esen/common/rotation.py:121`
- `Edgewise.forward` 的源码返回分支包括 `new_embedding`。`src/onescience/modules/layer/esen/esen_block.py:92`
- `SpectralAtomwise.forward` 的源码返回分支包括 `self.so3_linear_2(x)`。`src/onescience/modules/layer/esen/esen_block.py:170`
- `GridAtomwise.forward` 的源码返回分支包括 `self.SO3_grid['lmax_lmax'].from_grid(x_grid, self.lmax, self.lmax)`。`src/onescience/modules/layer/esen/esen_block.py:201`
- `GateActivation.forward` 的源码返回分支包括 `torch.cat((input_tensors_scalars, input_tensors_vectors), dim=1)`。`src/onescience/modules/layer/esen/nn/activation.py:39`
- `S2Activation.forward` 的源码返回分支包括 `torch.einsum('bai, zbac -> zic', from_grid_mat, x_grid)`。`src/onescience/modules/layer/esen/nn/activation.py:74`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `resolve_esen_jd_path` 的构造或函数参数包括 `jd_path=None`。`src/onescience/modules/func_utils/esen_path_utils.py:11`
- `init_edge_rot_mat` 的构造或函数参数包括 `edge_distance_vec`、`rot_clip=False`。`src/onescience/modules/layer/esen/common/rotation.py:19`
- `wigner_D` 的构造或函数参数包括 `lv`、`alpha`、`beta`、`gamma`、`_Jd`。`src/onescience/modules/layer/esen/common/rotation.py:82`
- `rotation_to_wigner` 的构造或函数参数包括 `edge_rot_mat`、`start_lmax`、`end_lmax`、`Jd`、`rot_clip=False`。`src/onescience/modules/layer/esen/common/rotation.py:121`
- `CoefficientMapping` 的构造或函数参数包括 `lmax`、`mmax`。`src/onescience/modules/layer/esen/common/so3.py:16`
- `SO3_Grid` 的构造或函数参数包括 `normalization='integral'`、`rescale=True`、`lmax`、`mmax`、`resolution=None`。`src/onescience/modules/layer/esen/common/so3.py:166`
- `Edgewise` 的构造或函数参数包括 `sphere_channels`、`hidden_channels`、`edge_channels_list`、`SO3_grid`、`cutoff`、`lmax`、`mmax`、`mappingReduced`、`act_type='gate'`。`src/onescience/modules/layer/esen/esen_block.py:22`
- `SpectralAtomwise` 的构造或函数参数包括 `sphere_channels`、`hidden_channels`、`SO3_grid`、`lmax`、`mmax`。`src/onescience/modules/layer/esen/esen_block.py:135`
- `GridAtomwise` 的构造或函数参数包括 `sphere_channels`、`hidden_channels`、`SO3_grid`、`lmax`、`mmax`。`src/onescience/modules/layer/esen/esen_block.py:177`
- `GateActivation` 的构造或函数参数包括 `num_channels`、`lmax`、`mmax`。`src/onescience/modules/layer/esen/nn/activation.py:13`

# key_dependencies

相关源码可见外部导入 `e3nn`、`numpy`、`torch`、`torch_scatter`。

OneScience 内部导入包括 `onescience.models.UMA`、`onescience.modules.func_utils`、`onescience.modules.layer`、`onescience.utils.uma`。

# usage_and_risks

保持所需阶数、旋转约定和权重配置。

- `init_edge_rot_mat` 断言 `torch.max(vec_dot) < 0.99`。`src/onescience/modules/layer/esen/common/rotation.py:19`
- `EquivariantLayerNormArray` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/esen/nn/layer_norm.py:46`
- `EquivariantLayerNormArraySphericalHarmonics` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/esen/nn/layer_norm.py:121`
- `EquivariantRMSNormArraySphericalHarmonicsV2` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/esen/nn/layer_norm.py:229`
- `EquivariantRMSNormArraySphericalHarmonicsV2.forward` 断言 `not self.std_balance_degrees`。`src/onescience/modules/layer/esen/nn/layer_norm.py:290`
- `PolynomialEnvelope` 构造阶段断言 `exponent > 0`。`src/onescience/modules/layer/esen/nn/radial.py:22`
- `SO2_m_Conv` 构造阶段断言 `self.mmax >= m`。`src/onescience/modules/layer/esen/nn/so2_layers.py:20`
- `SO2_Convolution` 构造阶段断言 `self.edge_channels_list is not None`。`src/onescience/modules/layer/esen/nn/so2_layers.py:71`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.esen-layers`。

- `src/onescience/modules/func_utils/esen_path_utils.py`
- `src/onescience/modules/layer/esen/common/rotation.py`
- `src/onescience/modules/layer/esen/common/so3.py`
- `src/onescience/modules/layer/esen/esen_block.py`
- `src/onescience/modules/layer/esen/nn/activation.py`
- `src/onescience/modules/layer/esen/nn/embedding.py`
- `src/onescience/modules/layer/esen/nn/layer_norm.py`
- `src/onescience/modules/layer/esen/nn/radial.py`
- `src/onescience/modules/layer/esen/nn/rank2.py`
- `src/onescience/modules/layer/esen/nn/so2_layers.py`
- `src/onescience/modules/layer/esen/nn/so3_layers.py`

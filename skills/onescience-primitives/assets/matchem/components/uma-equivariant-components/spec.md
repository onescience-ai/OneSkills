# component_info

UMA 的 SO(2) 和 SO(3) 等变层、旋转、采样和原子图辅助组件。

实现入口包括 `MOLEDGL`, `interval_intersection`, `Act`, `Sine`, `SIREN`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

保持 SO(2) 或 SO(3) 约定、邻域和专家路由对应，先核对无缓存模式的数值。

- `SIREN.forward` 调用的对象成员包括 `network`。`src/onescience/modules/func_utils/uma_basis.py:57`
- `ScaledSwiGLU.forward` 调用的对象成员包括 `w`、`act`。`src/onescience/modules/layer/uma_activation.py:35`
- `SwiGLU.forward` 调用的对象成员包括 `w`、`act`。`src/onescience/modules/layer/uma_activation.py:52`
- `EquivariantDropout.forward` 调用的对象成员包括 `drop`、`mul`。`src/onescience/modules/layer/uma_dropout.py:78`
- `EquivariantLayerNormArray.forward` 调用的对象成员包括 `affine_weight.narrow`。`src/onescience/modules/layer/uma_layer_norm.py:70`
- `EquivariantLayerNormArraySphericalHarmonics.forward` 调用的对象成员包括 `norm_l0`、`affine_weight.narrow`。`src/onescience/modules/layer/uma_layer_norm.py:172`
- `EquivariantRMSNormArraySphericalHarmonics.forward` 调用的对象成员包括 `affine_weight.narrow`。`src/onescience/modules/layer/uma_layer_norm.py:260`

# input_schema

等变表征、邻域图或旋转基，部分分支接收专家或 GPU 图配置。

- `MOLEDGL.forward` 的形参包括 `x`。`src/onescience/modules/block/uma_mole_block.py:99`
- `interval_intersection` 的形参包括 `interval1`、`interval2`。`src/onescience/modules/block/uma_mole_block.py:20`
- `Act.forward` 的形参包括 `input`。`src/onescience/modules/func_utils/uma_activations.py:16`
- `Sine.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/uma_basis.py:22`
- `SIREN.forward` 的形参包括 `X`。`src/onescience/modules/func_utils/uma_basis.py:57`
- `SINESmearing.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/uma_basis.py:81`
- `sum_partitions` 的形参包括 `x`、`partition_idxs`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:11`
- `get_counts` 的形参包括 `x`、`length`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:18`
- `compute_neighbors` 的形参包括 `data`、`edge_index`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:29`

# output_schema

旋转后的特征、图关系或分阶消息。

- `MOLEDGL.forward` 的源码返回分支包括 `r`。`src/onescience/modules/block/uma_mole_block.py:99`
- `interval_intersection` 的源码返回分支包括 `[start, end]`、None。`src/onescience/modules/block/uma_mole_block.py:20`
- `Act.forward` 的源码返回分支包括 `F.relu(input)`、`F.leaky_relu(input)`、`F.softplus(input, beta=1)`、`F.softplus(input, beta=1) - self.slope * F.relu(-input)`。`src/onescience/modules/func_utils/uma_activations.py:16`
- `Sine.forward` 的源码返回分支包括 `torch.sin(self.w0 * x)`。`src/onescience/modules/func_utils/uma_basis.py:22`
- `SIREN.forward` 的源码返回分支包括 `self.network(X)`。`src/onescience/modules/func_utils/uma_basis.py:57`
- `SINESmearing.forward` 的源码返回分支包括 `torch.cos(x)`、`torch.sin(x)`。`src/onescience/modules/func_utils/uma_basis.py:81`
- `sum_partitions` 的源码返回分支包括 `sums`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:11`
- `compute_neighbors` 的源码返回分支包括 `sum_partitions(num_neighbors, image_indptr)`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:29`
- `cg_change_mat` 的源码返回分支包括 `change_mat`。`src/onescience/modules/func_utils/uma_irreps.py:8`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `MOLEDGL` 的构造或函数参数包括 `in_features`、`out_features`、`num_experts`、`global_mole_tensors`、`bias`。`src/onescience/modules/block/uma_mole_block.py:77`
- `interval_intersection` 的构造或函数参数包括 `interval1`、`interval2`。`src/onescience/modules/block/uma_mole_block.py:20`
- `Act` 的构造或函数参数包括 `act`、`slope=0.05`。`src/onescience/modules/func_utils/uma_activations.py:9`
- `Sine` 的构造或函数参数包括 `w0=30.0`。`src/onescience/modules/func_utils/uma_basis.py:17`
- `SIREN` 的构造或函数参数包括 `layers`、`num_in_features`、`out_features`、`w0=30.0`、`initializer='siren'`、`c=6`。`src/onescience/modules/func_utils/uma_basis.py:26`
- `SINESmearing` 的构造或函数参数包括 `num_in_features`、`num_freqs=40`、`use_cosine=False`。`src/onescience/modules/func_utils/uma_basis.py:61`
- `sum_partitions` 的构造或函数参数包括 `x`、`partition_idxs`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:11`
- `get_counts` 的构造或函数参数包括 `x`、`length`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:18`
- `compute_neighbors` 的构造或函数参数包括 `data`、`edge_index`。`src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py:29`
- `cg_change_mat` 的构造或函数参数包括 `ang_mom`、`device='cpu'`。`src/onescience/modules/func_utils/uma_irreps.py:8`

# key_dependencies

相关源码可见外部导入 `e3nn`、`numpy`、`scipy`、`torch`。

OneScience 内部导入包括 `onescience.modules.block`、`onescience.modules.func_utils`、`onescience.modules.layer`。

# usage_and_risks

按分支核对角动量、旋转基、专家路由、GPU 图缓存边界和元素配置。

- `MOLEDGL` 构造阶段断言 `global_mole_tensors is not None`。`src/onescience/modules/block/uma_mole_block.py:77`
- `cg_change_mat` 条件 `ang_mom not in [2]` 成立时抛出 `NotImplementedError`。`src/onescience/modules/func_utils/uma_irreps.py:8`
- `init_edge_rot_mat` 断言 `torch.max(vec_dot) < 0.99`。`src/onescience/modules/func_utils/uma_rotation.py:14`
- `RotMatWignerCudaGraph` 构造阶段断言 `torch.cuda.is_initialized()`。`src/onescience/modules/func_utils/uma_rotation_cuda_graph.py:16`
- `EquivariantLayerNormArray` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/uma_layer_norm.py:40`
- `EquivariantLayerNormArraySphericalHarmonics` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/uma_layer_norm.py:115`
- `EquivariantRMSNormArraySphericalHarmonics` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/uma_layer_norm.py:225`
- `PolynomialEnvelope` 构造阶段断言 `exponent > 0`。`src/onescience/modules/layer/uma_radial.py:16`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.uma-equivariant-components`。

- `src/onescience/modules/block/uma_mole_block.py`
- `src/onescience/modules/func_utils/uma_activations.py`
- `src/onescience/modules/func_utils/uma_basis.py`
- `src/onescience/modules/func_utils/uma_graph/mixin.py`
- `src/onescience/modules/func_utils/uma_graph/radius_graph_pbc.py`
- `src/onescience/modules/func_utils/uma_irreps.py`
- `src/onescience/modules/func_utils/uma_mole_utils.py`
- `src/onescience/modules/func_utils/uma_path_utils.py`
- `src/onescience/modules/func_utils/uma_rotation.py`
- `src/onescience/modules/func_utils/uma_rotation_cuda_graph.py`
- `src/onescience/modules/func_utils/uma_sampling.py`
- `src/onescience/modules/func_utils/uma_so3.py`
- `src/onescience/modules/layer/uma_activation.py`
- `src/onescience/modules/layer/uma_dropout.py`
- `src/onescience/modules/layer/uma_layer_norm.py`
- `src/onescience/modules/layer/uma_radial.py`
- `src/onescience/modules/layer/uma_so2_layers.py`
- `src/onescience/modules/layer/uma_so3_layers.py`

# component_info

Equiformer V3 的原子边旋转、径向投影及等变注意力。

实现入口包括 `resolve_equiformer_v3_jd_path`, `check_activation_name`, `get_activation`, `has_scalars`, `GraphDropPath`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先固定边序及球谐约定，再用同一结构的旋转样本检验对应输出。

- `EquivariantDropout.forward` 调用的对象成员包括 `drop`。`src/onescience/modules/layer/equiformer_v3/drop.py:73`
- `EdgeDegreeEmbedding.forward` 调用的对象成员包括 `source_embedding`、`target_embedding`、`rad_func`。`src/onescience/modules/layer/equiformer_v3/input_block.py:74`
- `EquivariantLayerNorm.forward` 调用的对象成员包括 `affine_weight.narrow`。`src/onescience/modules/layer/equiformer_v3/layer_norm.py:54`
- `EquivariantSeparableLayerNorm.forward` 调用的对象成员包括 `norm_l0`。`src/onescience/modules/layer/equiformer_v3/layer_norm.py:148`
- `ScalarFeedForwardNetwork.forward` 调用的对象成员包括 `linear_1`、`act`、`dropout`、`linear_2`。`src/onescience/modules/layer/equiformer_v3/output_block.py:64`
- `RadialFunction.forward` 调用的对象成员包括 `net`。`src/onescience/modules/layer/equiformer_v3/radial_function.py:87`
- `SO2MLinear.forward` 调用的对象成员包括 `fc`。`src/onescience/modules/layer/equiformer_v3/so2_ops.py:46`

# input_schema

原子图特征、边方向、球谐阶数与径向参数。

- `resolve_equiformer_v3_jd_path` 的形参包括 `jd_path`。`src/onescience/modules/func_utils/equiformer_v3_path_utils.py:11`
- `check_activation_name` 的形参包括 `act_name`。`src/onescience/modules/layer/equiformer_v3/activation.py:9`
- `get_activation` 的形参包括 `act_name`、`lmax`、`mmax`、`grid_resolution_list`、`use_m_primary`。`src/onescience/modules/layer/equiformer_v3/activation.py:27`
- `has_scalars` 的形参包括 `act_name`。`src/onescience/modules/layer/equiformer_v3/activation.py:71`
- `GraphDropPath.forward` 的形参包括 `x`、`batch`。`src/onescience/modules/layer/equiformer_v3/drop.py:24`
- `EquivariantDropout.forward` 的形参包括 `x`。`src/onescience/modules/layer/equiformer_v3/drop.py:73`
- `drop_path` 的形参包括 `x`、`drop_prob`、`training`。`src/onescience/modules/layer/equiformer_v3/drop.py:4`
- `init_edge_rot_mat` 的形参包括 `edge_distance_vec`、`use_rotation_mask`。`src/onescience/modules/layer/equiformer_v3/edge_rot_mat.py:11`
- `PolynomialEnvelope.forward` 的形参包括 `distance`。`src/onescience/modules/layer/equiformer_v3/envelope.py:20`

# output_schema

旋转、投影或等变消息变换后的特征。

- `resolve_equiformer_v3_jd_path` 的源码返回分支包括 `str(path)`、`resolve_jd_path()`。`src/onescience/modules/func_utils/equiformer_v3_path_utils.py:11`
- `check_activation_name` 的源码返回分支包括 None。`src/onescience/modules/layer/equiformer_v3/activation.py:9`
- `get_activation` 的源码返回分支包括 `act_class(**args)`。`src/onescience/modules/layer/equiformer_v3/activation.py:27`
- `has_scalars` 的源码返回分支包括 `True`、`False`。`src/onescience/modules/layer/equiformer_v3/activation.py:71`
- `GraphDropPath.forward` 的源码返回分支包括 `out`。`src/onescience/modules/layer/equiformer_v3/drop.py:24`
- `EquivariantDropout.forward` 的源码返回分支包括 `x`、`out`。`src/onescience/modules/layer/equiformer_v3/drop.py:73`
- `drop_path` 的源码返回分支包括 `x`、`output`。`src/onescience/modules/layer/equiformer_v3/drop.py:4`
- `init_edge_rot_mat` 的源码返回分支包括 `edge_rot_mat`、`edge_rot_mat.detach()`。`src/onescience/modules/layer/equiformer_v3/edge_rot_mat.py:11`
- `PolynomialEnvelope.forward` 的源码返回分支包括 `outputs`。`src/onescience/modules/layer/equiformer_v3/envelope.py:20`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `resolve_equiformer_v3_jd_path` 的构造或函数参数包括 `jd_path=None`。`src/onescience/modules/func_utils/equiformer_v3_path_utils.py:11`
- `check_activation_name` 的构造或函数参数包括 `act_name`。`src/onescience/modules/layer/equiformer_v3/activation.py:9`
- `get_activation` 的构造或函数参数包括 `grid_resolution_list=None`、`act_name`、`lmax`、`mmax`、`use_m_primary=False`。`src/onescience/modules/layer/equiformer_v3/activation.py:27`
- `has_scalars` 的构造或函数参数包括 `act_name`。`src/onescience/modules/layer/equiformer_v3/activation.py:71`
- `GraphDropPath` 的构造或函数参数包括 `drop_prob=None`。`src/onescience/modules/layer/equiformer_v3/drop.py:15`
- `EquivariantDropout` 的构造或函数参数包括 `lmax`、`mmax`、`drop_prob`、`use_m_primary=False`。`src/onescience/modules/layer/equiformer_v3/drop.py:37`
- `drop_path` 的构造或函数参数包括 `x`、`drop_prob=0.0`、`training=False`。`src/onescience/modules/layer/equiformer_v3/drop.py:4`
- `init_edge_rot_mat` 的构造或函数参数包括 `use_rotation_mask=False`、`edge_distance_vec`。`src/onescience/modules/layer/equiformer_v3/edge_rot_mat.py:11`
- `PolynomialEnvelope` 的构造或函数参数包括 `cutoff=6.0`、`exponent=5`。`src/onescience/modules/layer/equiformer_v3/envelope.py:4`
- `EdgeDegreeEmbedding` 的构造或函数参数包括 `num_channels`、`edge_channels_list`、`use_atom_edge_embedding`、`rescale_factor`、`lmax`、`mmax`、`so3_rotation`、`max_num_elements`。`src/onescience/modules/layer/equiformer_v3/input_block.py:8`

# key_dependencies

相关源码可见外部导入 `e3nn`、`torch`、`torch_geometric`、`torch_scatter`。

OneScience 内部导入包括 `onescience.modules.func_utils`。

# usage_and_risks

输入、输出和 Wigner 变换采用配套的球谐阶数及边序。

- `EquivariantDropout.forward` 断言 `len(x.shape) == 3`。`src/onescience/modules/layer/equiformer_v3/drop.py:73`
- `init_edge_rot_mat` 断言 `torch.max(vec_dot) < 0.99`。`src/onescience/modules/layer/equiformer_v3/edge_rot_mat.py:11`
- `PolynomialEnvelope` 构造阶段断言 `exponent > 0`。`src/onescience/modules/layer/equiformer_v3/envelope.py:4`
- `EquivariantLayerNorm` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/equiformer_v3/layer_norm.py:30`
- `EquivariantSeparableLayerNorm` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/equiformer_v3/layer_norm.py:100`
- `EquivariantMergeLayerNorm` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/equiformer_v3/layer_norm.py:194`
- `EquivariantGraphAttentionStressHead` 构造阶段断言 `num_out_channels == 1`。`src/onescience/modules/layer/equiformer_v3/output_block.py:72`
- `FeedForwardNetworkStressHead` 构造阶段断言 `num_out_channels == 1`。`src/onescience/modules/layer/equiformer_v3/output_block.py:217`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.equiformer-v3-layers`。

- `src/onescience/modules/func_utils/equiformer_v3_path_utils.py`
- `src/onescience/modules/layer/equiformer_v3/activation.py`
- `src/onescience/modules/layer/equiformer_v3/drop.py`
- `src/onescience/modules/layer/equiformer_v3/edge_rot_mat.py`
- `src/onescience/modules/layer/equiformer_v3/envelope.py`
- `src/onescience/modules/layer/equiformer_v3/input_block.py`
- `src/onescience/modules/layer/equiformer_v3/layer_norm.py`
- `src/onescience/modules/layer/equiformer_v3/output_block.py`
- `src/onescience/modules/layer/equiformer_v3/radial_function.py`
- `src/onescience/modules/layer/equiformer_v3/so2_ops.py`
- `src/onescience/modules/layer/equiformer_v3/so3.py`
- `src/onescience/modules/layer/equiformer_v3/softmax.py`
- `src/onescience/modules/layer/equiformer_v3/transformer_block.py`
- `src/onescience/modules/layer/equiformer_v3/utils.py`
- `src/onescience/modules/layer/equiformer_v3/wigner.py`

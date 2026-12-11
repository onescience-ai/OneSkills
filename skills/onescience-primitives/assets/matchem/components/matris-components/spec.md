# component_info

MatRIS 的图构造、径向与交互层、预测头，以及可选融合算子。

实现入口包括 `AtomTypeEmbedding`, `EdgeBasisEmbedding`, `ThreebodyEmbedding`, `FusedSiLU`, `FusedSigmoid`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

用相同图输入比较基础与融合算子，再核对输出单位和数值精度。

- `AtomTypeEmbedding.forward` 调用的对象成员包括 `embedding`、`atom_swish_layer`。`src/onescience/modules/embedding/matris_embedding.py:31`
- `EdgeBasisEmbedding.forward` 调用的对象成员包括 `pairwise_rbf_expansion`、`threebody_rbf_expansion`、`edge_linear1`、`edge_linear2`、`edge_init_norm`、`swish_layer`。`src/onescience/modules/embedding/matris_embedding.py:113`
- `ThreebodyEmbedding.forward` 调用的对象成员包括 `expansion`、`angle_embedding`、`swish_layer`。`src/onescience/modules/embedding/matris_embedding.py:182`
- `SwishLayer.forward` 调用的对象成员包括 `act`、`linear`。`src/onescience/modules/func_utils/matris_func_utils.py:87`
- `AtomRef.forward` 调用的对象成员包括 `fc`。`src/onescience/modules/func_utils/matris_reference.py:34`
- `EnergyHead.forward` 调用的对象成员包括 `energy_head`、`pooling`。`src/onescience/modules/head/matris_head.py:66`
- `MagmomHead.forward` 调用的对象成员包括 `magmom_head`。`src/onescience/modules/head/matris_head.py:123`

# input_schema

物种、坐标和邻域图，按实现提供径向特征或扩展后端参数。

- `AtomTypeEmbedding.forward` 的形参包括 `atom_type`。`src/onescience/modules/embedding/matris_embedding.py:31`
- `EdgeBasisEmbedding.forward` `graphs` 中直接读取 `edge_lengths`、`undirected2directed`、`directed2undirected`。`src/onescience/modules/embedding/matris_embedding.py:113`
- `ThreebodyEmbedding.forward` `graphs` 中直接读取 `unit_edge_vectors`、`line_graph_dict`。`src/onescience/modules/embedding/matris_embedding.py:182`
- `FusedSiLU.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/matris_func_utils.py:17`
- `FusedSigmoid.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/matris_func_utils.py:31`
- `SwishLayer.forward` 的形参包括 `feas`。`src/onescience/modules/func_utils/matris_func_utils.py:87`
- `process_graphs` 的形参包括 `graphs`、`compute_stress`。`src/onescience/modules/func_utils/matris_graph.py:6`
- `AtomRef.forward` 的形参包括 `graphs`。`src/onescience/modules/func_utils/matris_reference.py:34`
- `EnergyHead.forward` `batch_graph` 中直接读取 `atom_segment`。`src/onescience/modules/head/matris_head.py:66`

# output_schema

图、物理中间量、预测头结果或等价融合结果。

- `AtomTypeEmbedding.forward` 的源码返回分支包括 `node_feat`。`src/onescience/modules/embedding/matris_embedding.py:31`
- `EdgeBasisEmbedding.forward` 的源码返回分支包括 元组 `(edge_feat, smooth_weight)`。`src/onescience/modules/embedding/matris_embedding.py:113`
- `ThreebodyEmbedding.forward` 的源码返回分支包括 `threebody_feat`。`src/onescience/modules/embedding/matris_embedding.py:182`
- `FusedSiLU.forward` 的源码返回分支包括 `fused_silu(x)`、`torch.nn.functional.silu(x)`。`src/onescience/modules/func_utils/matris_func_utils.py:17`
- `FusedSigmoid.forward` 的源码返回分支包括 `fused_sigmoid(x)`、`torch.nn.functional.sigmoid(x)`。`src/onescience/modules/func_utils/matris_func_utils.py:31`
- `SwishLayer.forward` 的源码返回分支包括 `self.act(self.linear(feas))`。`src/onescience/modules/func_utils/matris_func_utils.py:87`
- `process_graphs` 的源码返回分支包括 `batched_graph`。`src/onescience/modules/func_utils/matris_graph.py:6`
- `AtomRef.forward` 的源码返回分支包括 `ref_energy`。`src/onescience/modules/func_utils/matris_reference.py:34`
- `EnergyHead.forward` 的源码返回分支包括 `total_energy`。`src/onescience/modules/head/matris_head.py:66`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `AtomTypeEmbedding` 的构造或函数参数包括 `atom_feat_dim`、`max_num_elements=94`。`src/onescience/modules/embedding/matris_embedding.py:15`
- `EdgeBasisEmbedding` 的构造或函数参数包括 `pairwise_cutoff=6`、`three_body_cutoff=4`、`edge_feat_dim=128`、`num_radial=7`、`envelope_exponent=8`、`distance_expansion='Bessel'`、`learnable=False`。`src/onescience/modules/embedding/matris_embedding.py:41`
- `ThreebodyEmbedding` 的构造或函数参数包括 `cutoff=6`、`three_body_feat_dim=128`、`num_angular=7`、`max_n=4`、`max_l=4`、`three_body_expansion='fourier'`、`learnable=True`。`src/onescience/modules/embedding/matris_embedding.py:150`
- `SwishLayer` 的构造或函数参数包括 `input_dim=128`、`output_dim=128`、`bias=True`。`src/onescience/modules/func_utils/matris_func_utils.py:70`
- `process_graphs` 的构造或函数参数包括 `graphs`、`compute_stress=True`。`src/onescience/modules/func_utils/matris_graph.py:6`
- `AtomRef` 的构造或函数参数包括 `reference_energy=None`、`is_intensive=True`、`max_num_elements=94`。`src/onescience/modules/func_utils/matris_reference.py:14`
- `EnergyHead` 的构造或函数参数包括 `feat_dim=128`、`hidden_dim=128`、`output_dim=1`、`activation_type='silu'`、`mlp_type='GateMLP'`。`src/onescience/modules/head/matris_head.py:18`
- `MagmomHead` 的构造或函数参数包括 `feat_dim=128`、`hidden_dim=128`、`output_dim=1`、`activation_type='silu'`、`mlp_type='GateMLP'`。`src/onescience/modules/head/matris_head.py:77`
- `ForceStressHead` 的构造或函数参数包括 `feat_dim=128`、`hidden_dim=128`、`output_dim=3`、`activation_type='silu'`、`is_conservation=True`、`mlp_type='GateMLP'`。`src/onescience/modules/head/matris_head.py:136`
- `Graph_Attention_Layer` 的构造或函数参数包括 `node_feat_dim=128`、`edge_feat_dim=128`、`hidden_dim=128`、`dropout=0.0`、`activation_type='silu'`、`norm_type='layer'`、`use_bias=False`、`mlp_type='GateMLP'`、`use_fp16=False`。`src/onescience/modules/layer/matris_interaction.py:17`

# key_dependencies

相关源码可见外部导入 `numpy`、`pymatgen`、`torch`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.modules.func_utils`、`onescience.modules.layer`、`onescience.modules.utils`。

# usage_and_risks

分别核对图索引、元素表和扩展后端，比较融合与基本实现时保持数据一致。

- `ForceStressHead.forward` 断言 `total_energy is not None`。`src/onescience/modules/head/matris_head.py:193`
- `ForceStressHead.forward` 断言 `node_feat is not None`。`src/onescience/modules/head/matris_head.py:193`
- `ForceStressHead.forward` 断言 `edge_feat is not None`。`src/onescience/modules/head/matris_head.py:193`
- `PolynomialEnvelope` 构造阶段断言 `envelope_exponent > 0`。`src/onescience/modules/layer/matris_radial.py:8`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.matris-components`。

- `src/onescience/modules/embedding/matris_embedding.py`
- `src/onescience/modules/func_utils/matris_func_utils.py`
- `src/onescience/modules/func_utils/matris_graph.py`
- `src/onescience/modules/func_utils/matris_reference.py`
- `src/onescience/modules/head/matris_head.py`
- `src/onescience/modules/layer/matris_interaction.py`
- `src/onescience/modules/layer/matris_radial.py`
- `src/onescience/modules/utils/matris_op/fuse_basis_func.py`
- `src/onescience/modules/utils/matris_op/fuse_sigmoid_op.py`
- `src/onescience/modules/utils/matris_op/fused_silu_op.py`

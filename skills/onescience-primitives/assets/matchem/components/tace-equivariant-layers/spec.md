# component_info

TACE 的径向基、长程层、表示布局和多种等变张量后端。

实现入口包括 `factorial`, `double_factorial`, `delta_tensor`, `e3nnCueScatterTensorProduct`, `e3nnCueTensorProduct`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按 cart、e3nn 或 Equinox 表示匹配组件，用旋转或平移等价输入校验张量约定。

- `e3nnCueScatterTensorProduct.forward` 调用的对象成员包括 `reshape2`、`cueq_tp`、`reshape1`。`src/onescience/modules/layer/tace/backends/cue/_tp_scatter.py:60`
- `e3nnCueTensorProduct.forward` 调用的对象成员包括 `reshape1`、`reshape2`、`reshape3`、`cueq_tp`。`src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py:77`
- `e3nnEqtTensorProduct.forward` 调用的对象成员包括 `reshap3.inverse`、`eqt_tp`、`reshap1`、`reshap2`。`src/onescience/modules/layer/tace/backends/eqt/_tp_uuu.py:51`
- `e3nnOeqTensorProduct.forward` 调用的对象成员包括 `oeq_tp`。`src/onescience/modules/layer/tace/backends/oeq/_tp_scatter.py:51`
- `e3nnOeqScatterTensorProduct.forward` 调用的对象成员包括 `oeq_tp`。`src/onescience/modules/layer/tace/backends/oeq/_tp_scatter.py:88`
- `LinearEdgeEmbedding.forward` 调用的对象成员包括 `radial_proj`。`src/onescience/modules/layer/tace/cart/edge.py:33`
- `NonLinearEdgeEmbedding.forward` 调用的对象成员包括 `act`、`radial_proj`。`src/onescience/modules/layer/tace/cart/edge.py:42`

# input_schema

图拓扑、相对几何、分阶基及后端所需布局。

- `factorial` 的形参包括 `n`。`src/onescience/modules/layer/tace/angular.py:21`
- `double_factorial` 的形参包括 `n`。`src/onescience/modules/layer/tace/angular.py:28`
- `delta_tensor` 的形参包括 `i`、`j`、`ndim`、`device`、`dtype`。`src/onescience/modules/layer/tace/angular.py:42`
- `e3nnCueScatterTensorProduct.forward` 的形参包括 `x`、`y`、`w`、`edge_index`。`src/onescience/modules/layer/tace/backends/cue/_tp_scatter.py:60`
- `e3nnCueTensorProduct.forward` 的形参包括 `x`、`y`、`ws`。`src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py:77`
- `satisfy` 的形参包括 `l1`、`l2`、`restriction`。`src/onescience/modules/layer/tace/backends/cue/paths.py:26`
- `generate_cueq_paths` 的形参包括 `irreps_out`、`irreps_in1`、`irreps_in2`、`l1l2`、`l2l3`、`l3l1`。`src/onescience/modules/layer/tace/backends/cue/paths.py:45`
- `generate_cueq_uuu_paths` 的形参包括 `irreps_out`、`irreps_in1`、`irreps_in2`、`l1l2`、`l2l3`、`l3l1`、`trainable`。`src/onescience/modules/layer/tace/backends/cue/paths.py:103`
- `e3nnEqtTensorProduct.forward` 的形参包括 `x`、`y`、`w`。`src/onescience/modules/layer/tace/backends/eqt/_tp_uuu.py:51`

# output_schema

等变层表征、径向特征或读出项。

- `factorial` 的源码返回分支包括 `result`。`src/onescience/modules/layer/tace/angular.py:21`
- `double_factorial` 的源码返回分支包括 `result`。`src/onescience/modules/layer/tace/angular.py:28`
- `delta_tensor` 的源码返回分支包括 `delta`。`src/onescience/modules/layer/tace/angular.py:42`
- `e3nnCueScatterTensorProduct.forward` 的源码返回分支包括 `self.reshape2(self.cueq_tp([w, self.reshape1(x), y], {1: edge_index[0]}, {0: x}, {0: edge_index[1]})[0])`。`src/onescience/modules/layer/tace/backends/cue/_tp_scatter.py:60`
- `e3nnCueTensorProduct.forward` 的源码返回分支包括 `self.reshape3(self.cueq_tp(inputs)[0])`。`src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py:77`
- `satisfy` 的源码返回分支包括 `True`、`l1 < l2`、`l1 <= l2`、`l1 > l2`。`src/onescience/modules/layer/tace/backends/cue/paths.py:26`
- `generate_cueq_uuu_paths` 的源码返回分支包括 元组 `(descriptor, o3.Irreps(actual_e3nn_irreps_out))`。`src/onescience/modules/layer/tace/backends/cue/paths.py:103`
- `e3nnEqtTensorProduct.forward` 的源码返回分支包括 `self.reshap3.inverse(self.eqt_tp(self.reshap1(x), self.reshap2(y), w))`。`src/onescience/modules/layer/tace/backends/eqt/_tp_uuu.py:51`
- `SparseMul.forward` 的源码返回分支包括 `ret`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/sparse_product.py:75`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `factorial` 的构造或函数参数包括 `n`。`src/onescience/modules/layer/tace/angular.py:21`
- `double_factorial` 的构造或函数参数包括 `n`。`src/onescience/modules/layer/tace/angular.py:28`
- `delta_tensor` 的构造或函数参数包括 `ndim`、`dtype=None`、`i`、`j`、`device=None`。`src/onescience/modules/layer/tace/angular.py:42`
- `e3nnCueScatterTensorProduct` 的构造或函数参数包括 `irreps_in1`、`irreps_in2`、`irreps_out`、`l1l2=None`、`l2l3=None`、`l3l1=None`。`src/onescience/modules/layer/tace/backends/cue/_tp_scatter.py:21`
- `e3nnCueTensorProduct` 的构造或函数参数包括 `irreps_in1`、`irreps_in2`、`irreps_out`、`l1l2=None`、`l2l3=None`、`l3l1=None`、`trainable=False`。`src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py:24`
- `satisfy` 的构造或函数参数包括 `l1`、`l2`、`restriction=None`。`src/onescience/modules/layer/tace/backends/cue/paths.py:26`
- `generate_cueq_paths` 的构造或函数参数包括 `irreps_out`、`irreps_in1`、`irreps_in2`、`l1l2=None`、`l2l3=None`、`l3l1=None`。`src/onescience/modules/layer/tace/backends/cue/paths.py:45`
- `generate_cueq_uuu_paths` 的构造或函数参数包括 `irreps_out`、`irreps_in1`、`irreps_in2`、`l1l2=None`、`l2l3=None`、`l3l1=None`、`trainable=False`。`src/onescience/modules/layer/tace/backends/cue/paths.py:103`
- `e3nnEqtTensorProduct` 的构造或函数参数包括 `irreps_in1`、`irreps_in2`、`irreps_out`、`num_channel`、`path`、`trainable`。`src/onescience/modules/layer/tace/backends/eqt/_tp_uuu.py:14`
- `indexed_mul_scale_gather_cpu` 的构造或函数参数包括 `scale=None`、`out_size=None`、`input1`、`input2`、`index1=None`、`index2=None`、`seg=None`、`segment_index=None`、`gather_index=None`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/sparse_product.py:10`

# key_dependencies

相关源码可见外部导入 `ase`、`e3nn`、`matplotlib`、`numpy`、`opt_einsum_fx`、`scipy`、`torch`、`torch_geometric`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.modules.layer`、`onescience.utils.tace`。

# usage_and_risks

cart、e3nn 与 Equinox 实现使用各自的表示及权重布局。

- `e3nnCueTensorProduct.forward` 条件 `ws is None` 成立时抛出 `ValueError`。`src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py:77`
- `generate_cueq_uuu_paths` 条件 `mul1 != mul2` 成立时抛出 `ValueError`。`src/onescience/modules/layer/tace/backends/cue/paths.py:103`
- `indexed_mul_scale_gather_cpu` 条件 `segment_index is None` 成立时抛出 `RuntimeError`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/sparse_product.py:10`
- `TensorProduct` 构造阶段断言 `not internal_weights or (channels_in1 is not None and channels_in2 is not None and (channels_out is not None))`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/tensor_products.py:123`
- `TensorProduct.forward` 断言 `input1.shape[-2] == self.irreps_in1_dim`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/tensor_products.py:185`
- `TensorProduct.forward` 断言 `input2.shape[-2] == self.irreps_in2_dim`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/tensor_products.py:185`
- `TensorProduct.forward` 断言 `input1.shape[-1] == input2.shape[-1] == self.channels_in1`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/tensor_products.py:185`
- `OneHotToAtomicEnergy` 构造阶段断言 `atomic_energies is not None`。`src/onescience/modules/layer/tace/blocks.py:250`

不同后端的表示和权重布局分别管理。加入低阶/高阶块需复核表示连接、配置键与训练权重。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.tace-equivariant-layers`。

- `src/onescience/modules/layer/tace/angular.py`
- `src/onescience/modules/layer/tace/backends/cue/_tp_scatter.py`
- `src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py`
- `src/onescience/modules/layer/tace/backends/cue/paths.py`
- `src/onescience/modules/layer/tace/backends/eqt/_tp_uuu.py`
- `src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/sparse_product.py`
- `src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/tensor_products.py`
- `src/onescience/modules/layer/tace/backends/oeq/_tp_scatter.py`
- `src/onescience/modules/layer/tace/blocks.py`
- `src/onescience/modules/layer/tace/cart/base.py`
- `src/onescience/modules/layer/tace/cart/basis_change.py`
- `src/onescience/modules/layer/tace/cart/default.py`
- `src/onescience/modules/layer/tace/cart/dropout.py`
- `src/onescience/modules/layer/tace/cart/edge.py`
- `src/onescience/modules/layer/tace/cart/fused.py`
- `src/onescience/modules/layer/tace/cart/inter.py`
- `src/onescience/modules/layer/tace/cart/layer_norm.py`
- `src/onescience/modules/layer/tace/cart/les.py`
- `src/onescience/modules/layer/tace/cart/linear.py`
- `src/onescience/modules/layer/tace/cart/node.py`
- `src/onescience/modules/layer/tace/cart/nonlinear.py`
- `src/onescience/modules/layer/tace/cart/paths.py`
- `src/onescience/modules/layer/tace/cart/prod.py`
- `src/onescience/modules/layer/tace/cart/readout.py`
- `src/onescience/modules/layer/tace/cart/representation.py`
- `src/onescience/modules/layer/tace/cart/residual.py`
- `src/onescience/modules/layer/tace/cart/ue.py`
- `src/onescience/modules/layer/tace/e3nn/base.py`
- `src/onescience/modules/layer/tace/e3nn/basis_change.py`
- `src/onescience/modules/layer/tace/e3nn/default.py`
- `src/onescience/modules/layer/tace/e3nn/dropout.py`
- `src/onescience/modules/layer/tace/e3nn/edge.py`
- `src/onescience/modules/layer/tace/e3nn/fused.py`
- `src/onescience/modules/layer/tace/e3nn/inter.py`
- `src/onescience/modules/layer/tace/e3nn/layer_norm.py`
- `src/onescience/modules/layer/tace/e3nn/legacy_so2.py`
- `src/onescience/modules/layer/tace/e3nn/les.py`
- `src/onescience/modules/layer/tace/e3nn/node.py`
- `src/onescience/modules/layer/tace/e3nn/nonlinear.py`
- `src/onescience/modules/layer/tace/e3nn/o2.py`
- `src/onescience/modules/layer/tace/e3nn/paths.py`
- `src/onescience/modules/layer/tace/e3nn/prod.py`
- `src/onescience/modules/layer/tace/e3nn/readout.py`
- `src/onescience/modules/layer/tace/e3nn/representation.py`
- `src/onescience/modules/layer/tace/e3nn/residual.py`
- `src/onescience/modules/layer/tace/e3nn/ue.py`
- `src/onescience/modules/layer/tace/e3nn/wigner6j.py`
- `src/onescience/modules/layer/tace/eqx/co3/cartesian_harmonics.py`
- `src/onescience/modules/layer/tace/eqx/co3/gate.py`
- `src/onescience/modules/layer/tace/eqx/co3/irreps.py`
- `src/onescience/modules/layer/tace/eqx/co3/linear.py`
- `src/onescience/modules/layer/tace/eqx/co3/projector.py`
- `src/onescience/modules/layer/tace/eqx/co3/tensor_product.py`
- `src/onescience/modules/layer/tace/eqx/co3/utils.py`
- `src/onescience/modules/layer/tace/eqx/o2/asymmetric_contraction.py`
- `src/onescience/modules/layer/tace/eqx/o2/circular_harmonics.py`
- `src/onescience/modules/layer/tace/eqx/o2/gate.py`
- `src/onescience/modules/layer/tace/eqx/o2/irreps.py`
- `src/onescience/modules/layer/tace/eqx/o2/linear.py`
- `src/onescience/modules/layer/tace/eqx/o2/local_frame.py`
- `src/onescience/modules/layer/tace/eqx/o2/rotation_matrix.py`
- `src/onescience/modules/layer/tace/eqx/o2/tensor_product.py`
- `src/onescience/modules/layer/tace/eqx/o2/wigner.py`
- `src/onescience/modules/layer/tace/ictd.py`
- `src/onescience/modules/layer/tace/kspace.py`
- `src/onescience/modules/layer/tace/layout.py`
- `src/onescience/modules/layer/tace/linear.py`
- `src/onescience/modules/layer/tace/mag.py`
- `src/onescience/modules/layer/tace/mlp.py`
- `src/onescience/modules/layer/tace/radial.py`
- `src/onescience/modules/layer/tace/s2.py`
- `src/onescience/modules/layer/tace/softmax.py`
- `src/onescience/modules/layer/tace/time_reversal.py`
- `src/onescience/modules/layer/tace/utils.py`
- `src/onescience/modules/layer/tace/zemin.py`

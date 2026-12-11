# architecture_overview

FIGConvUNet 将点特征投影到多个因式分解的隐式网格，用二维卷积与网格间通信处理后再映回点。

`FIGConvUNet` 的成员中，`point_feature_to_grids` 对应 `nn.ModuleList`、`down_blocks` 对应 `nn.ModuleList`、`up_blocks` 对应 `nn.ModuleList`、`convert_to_orig` 对应 `GridFeatureMemoryFormatConverter`、`grid_pools` 对应 `nn.ModuleList`。`src/onescience/models/figconvnet/figconvunet.py:107`

# parameter_scale

网格层数、各层通道、包围盒与各因式分解网格的分辨率控制规模。

- `FIGConvUNet` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel_size`、`hidden_channels`、`mlp_channels=[512, 512]`、`voxel_size=None`、`use_rel_pos_embed=True`、`pos_encode_dim=32`、`to_point_sample_method='graphconv'`。`src/onescience/models/figconvnet/figconvunet.py:107`

# architecture_structure

点特征投影到因式分解的隐式网格，中间执行卷积、网格通信和多层恢复，再投影回点。

- `FIGConvUNet` 的构造成员包括 `point_feature_to_grids`（`nn.ModuleList`）、`down_blocks`（`nn.ModuleList`）、`up_blocks`（`nn.ModuleList`）、`convert_to_orig`（`GridFeatureMemoryFormatConverter`）、`grid_pools`（`nn.ModuleList`）、`mlp`（`MLP`）、`mlp_projection`（`nn.Linear`）。`src/onescience/models/figconvnet/figconvunet.py:107`

# input_schema

点坐标 vertices 和可选对齐的点特征 features，坐标须匹配构造的网格包围盒。

- `FIGConvUNet.forward` 的形参包括 `vertices`、`features`。`src/onescience/models/figconvnet/figconvunet.py:351`

# output_schema

forward 实际返回点级特征和 drag_pred 二元组。

- `FIGConvUNet.forward` 的源码返回分支包括 元组 `(out_point_features.features, drag_pred)`。`src/onescience/models/figconvnet/figconvunet.py:351`

# shape_transformations

点级 features 经网格转换后在各因式分解网格中处理，最后恢复为输入顶点对应的点特征和独立汇总结果。

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`。

OneScience 内部导入包括 `onescience.models.figconvnet`、`onescience.models.meta`。

# common_modification_points

更换包围盒、网格内存布局或采样方式后，优先检查落在边界外的点以及点到网格索引。

- `FIGConvUNet.forward` 调用的对象成员包括 `vertex_to_point_features`、`_grid_forward`、`to_point`、`projection`。`src/onescience/models/figconvnet/figconvunet.py:351`

# implementation_risks

保留物理坐标范围、网格格式和采样关系。forward 返回 (点特征, drag_pred)，即使类型注解只标注 Tensor。无输入点特征时从 vertices 构造。

- `FIGConvUNet` 构造阶段断言 `isinstance(pooling_layers, list)`。`src/onescience/models/figconvnet/figconvunet.py:107`
- `FIGConvUNet` 构造阶段断言 `layer <= num_levels`。`src/onescience/models/figconvnet/figconvunet.py:107`

forward 的类型注解是 Tensor，但当前实现实际返回 (out_point_features.features, drag_pred)。调用者应解包两个结果。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.figconvnet`。

- `src/onescience/models/figconvnet/figconvunet.py`

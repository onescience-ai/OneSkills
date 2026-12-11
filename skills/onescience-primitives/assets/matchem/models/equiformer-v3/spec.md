# architecture_overview

在原子图上以等变球谐特征与邻域注意力求解原子体系属性，另有 DeNS 构型去噪变体。

`EquiformerV3_OC` 的成员中，`distance_expansion` 对应 `GaussianSmearing`、`so3_rotation` 对应 `SO3Rotation`、`edge_degree_embedding` 对应 `EdgeDegreeEmbedding`、`norm` 对应 `get_normalization_layer`、`energy_block` 对应 `ScalarFeedForwardNetwork`。`src/onescience/models/equiformer_v3/equiformer_v3.py:51`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `EquiformerV3_OC` 的构造或函数参数包括 `otf_graph=True`、`max_radius=12.0`、`num_layers=12`、`num_channels=128`、`attn_hidden_channels=64`、`num_heads=8`、`attn_alpha_channels=32`、`attn_value_channels=16`、`ffn_hidden_channels=128`。`src/onescience/models/equiformer_v3/equiformer_v3.py:51`
- `EquiformerV3DeNS_OC` 的构造或函数参数包括 `otf_graph=True`、`max_radius=12.0`、`num_layers=12`、`num_channels=128`、`attn_hidden_channels=64`、`num_heads=8`、`attn_alpha_channels=32`、`attn_value_channels=16`、`ffn_hidden_channels=128`。`src/onescience/models/equiformer_v3/equiformer_v3_dens.py:27`

# architecture_structure

元素及邻域图提供原子特征。等变注意力更新分阶表示，再由输出模块得到任务量。

- `EquiformerV3_OC` 的构造成员包括 `distance_expansion`（`GaussianSmearing`）、`so3_rotation`（`SO3Rotation`）、`edge_degree_embedding`（`EdgeDegreeEmbedding`）、`norm`（`get_normalization_layer`）、`energy_block`（`ScalarFeedForwardNetwork`）、`force_block`（`EquivariantGraphAttention`）、`stress_block`（`FeedForwardNetworkStressHead`）。`src/onescience/models/equiformer_v3/equiformer_v3.py:51`

# input_schema

原子图与几何，周期分支需晶胞及图构建相关信息。

- `EquiformerV3_OC.forward` 的形参包括 `data`。`src/onescience/models/equiformer_v3/equiformer_v3.py:671`

# output_schema

原子体系属性，输出字段随配置与任务头变化。

- `EquiformerV3_OC.forward` 的源码返回分支包括 `outputs`。`src/onescience/models/equiformer_v3/equiformer_v3.py:671`

# shape_transformations

原子和边张量沿图的固定索引传播，周期位移须和边序一致。

# key_dependencies

相关源码可见外部导入 `e3nn`、`torch`。

OneScience 内部导入包括 `onescience.modules.func_utils`、`onescience.modules.layer`、`onescience.utils.uma`。

相关组件原语为 `matchem.components.equiformer-v3-layers`。

# common_modification_points

改截断或球谐阶数时重新构建图并检查表示维；改 DeNS 任务时保持保留的物理输出键清晰。

- `EquiformerV3_OC.forward` 调用的对象成员包括 `_forward_direct`、`_forward_gradient`。`src/onescience/models/equiformer_v3/equiformer_v3.py:671`

# implementation_risks

原子图的晶胞、周期偏移、距离截断和元素类型须与任务匹配。DeNS 的噪声训练分支与普通属性预测分支分别解释。

- `EquiformerV3_OC` 构造阶段断言 `len(self.gradient_checkpointing_block_list) == self.num_layers`。`src/onescience/models/equiformer_v3/equiformer_v3.py:51`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.equiformer-v3`。

- `src/onescience/models/equiformer_v3/equiformer_v3.py`
- `src/onescience/models/equiformer_v3/equiformer_v3_dens.py`

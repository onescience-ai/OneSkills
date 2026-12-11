# architecture_overview

eSEN 系列采用 SO(3) 等变骨干，为原子能量、力和应力提供不同头，并有 DeNS 变体。

`eSEN_Backbone` 的成员中，`mappingReduced` 对应 `CoefficientMapping`、`SO3_grid` 对应 `nn.ModuleDict`、`sphere_embedding` 对应 `nn.Embedding`、`distance_expansion` 对应 `GaussianSmearing`、`distance_expansion` 对应 `EnvelopedBesselBasis`。`src/onescience/models/esen/esen.py:42`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `eSEN_Backbone` 的构造或函数参数包括 `sphere_channels=128`、`grid_resolution=None`、`otf_graph=False`、`cutoff=5.0`、`edge_channels=128`、`num_layers=2`、`hidden_channels=128`、`norm_type='rms_norm_sh'`、`mlp_type='grid'`。`src/onescience/models/esen/esen.py:42`
- `MLP_EFS_Head` 的构造或函数参数包括 `backbone`。`src/onescience/models/esen/esen.py:403`
- `MLP_Energy_Head` 的构造或函数参数包括 `backbone`、`reduce='sum'`。`src/onescience/models/esen/esen.py:467`
- `eSEN_DeNS_Backbone` 的构造或函数参数包括 `sphere_channels=128`、`grid_resolution=None`、`otf_graph=False`、`cutoff=5.0`、`edge_channels=128`、`num_layers=2`、`hidden_channels=128`、`norm_type='rms_norm_sh'`、`mlp_type='grid'`。`src/onescience/models/esen/esen_dens.py:44`

# architecture_structure

SO(3) 骨干编码原子邻域，能量头、独立力头或 EFS 头读取隐特征。

- `eSEN_Backbone` 的构造成员包括 `mappingReduced`（`CoefficientMapping`）、`SO3_grid`（`nn.ModuleDict`）、`sphere_embedding`（`nn.Embedding`）、`distance_expansion`（`GaussianSmearing`）、`distance_expansion`（`EnvelopedBesselBasis`）、`source_embedding`（`nn.Embedding`）、`target_embedding`（`nn.Embedding`）。`src/onescience/models/esen/esen.py:42`
- `MLP_EFS_Head` 的构造成员包括 `energy_block`（`nn.Sequential`）。`src/onescience/models/esen/esen.py:403`
- `MLP_Energy_Head` 的构造成员包括 `energy_block`（`nn.Sequential`）。`src/onescience/models/esen/esen.py:467`
- `eSEN_DeNS_Backbone` 的构造成员包括 `mappingReduced`（`CoefficientMapping`）、`SO3_grid`（`nn.ModuleDict`）、`sphere_embedding`（`nn.Embedding`）、`distance_expansion`（`GaussianSmearing`）、`distance_expansion`（`EnvelopedBesselBasis`）、`source_embedding`（`nn.Embedding`）、`target_embedding`（`nn.Embedding`）。`src/onescience/models/esen/esen_dens.py:44`

# input_schema

原子图字典及周期几何。输出头接收等变骨干表征。

- `eSEN_Backbone.forward` `data_dict` 中直接读取 `atomic_numbers`、`pos`、`natoms`、`batch`、`cell`、`nedges`、`cell_offsets`、`edge_index`、`atomic_numbers_full`、`batch_full`。`src/onescience/models/esen/esen.py:230`
- `MLP_EFS_Head.forward` `emb` 中直接读取 `node_embedding`、`displacement`、`orig_cell`，`data` 中直接读取 `natoms`、`pos`、`batch`、`cell`。`src/onescience/models/esen/esen.py:424`
- `MLP_Energy_Head.forward` `emb` 中直接读取 `node_embedding`，`data_dict` 中直接读取 `natoms`、`batch`。`src/onescience/models/esen/esen.py:482`
- `eSEN_DeNS_Backbone.forward` `data_dict` 中直接读取 `atomic_numbers`、`pos`、`natoms`、`batch`、`cell`、`nedges`、`cell_offsets`、`edge_index`、`atomic_numbers_full`、`batch_full`。`src/onescience/models/esen/esen_dens.py:237`

# output_schema

骨干提供原子表征。头可返回能量、力及所选应力输出。

- `eSEN_Backbone.forward` 的源码返回分支包括 `out`。`src/onescience/models/esen/esen.py:230`
- `MLP_EFS_Head.forward` 的源码返回分支包括 `outputs`。`src/onescience/models/esen/esen.py:424`
- `MLP_Energy_Head.forward` 的源码返回分支包括 字典字段 `energy`。`src/onescience/models/esen/esen.py:482`
- `eSEN_DeNS_Backbone.forward` 的源码返回分支包括 `out`。`src/onescience/models/esen/esen_dens.py:237`

# shape_transformations

隐特征按原子组织。图级能量和原子级力分别按图索引及原子顺序解释。

- `eSEN_Backbone.forward` 中 `displacement` 取 `displacement.view(-1, 3, 3).expand(num_batch, 3, 3)`，`cell_per_edge` 取 `data_dict['cell'].repeat_interleave(data_dict['nedges'], dim=0)`，`x_edge` 取 `torch.cat((edge_distance_embedding, source_embedding, target_embedding), dim=1)`。`src/onescience/models/esen/esen.py:230`
- `MLP_EFS_Head.forward` 中 `node_energy` 取 `self.energy_block(emb['node_embedding'].narrow(1, 0, 1).squeeze()).view(-1, 1, 1)`，`virial` 取 `grads[1].view(-1, 3, 3)`，`volume` 取 `torch.det(data['cell']).abs().unsqueeze(-1)`，`outputs[stress_key]` 取 `stress.view(-1, 9)`。`src/onescience/models/esen/esen.py:424`
- `MLP_Energy_Head.forward` 中 `node_energy` 取 `self.energy_block(emb['node_embedding'].narrow(1, 0, 1).squeeze()).view(-1, 1, 1)`。`src/onescience/models/esen/esen.py:482`
- `eSEN_DeNS_Backbone.forward` 中 `displacement` 取 `displacement.view(-1, 3, 3).expand(num_batch, 3, 3)`，`cell_per_edge` 取 `data_dict['cell'].repeat_interleave(data_dict['nedges'], dim=0)`，`force_sh` 取 `force_sh.view(num_atoms, (self.lmax + 1) ** 2, 1)`，`noise_mask_tensor` 取 `data_dict.noise_mask.view(-1, 1, 1)`，`force_norm` 取 `force_norm.view(-1, 1, 1)`。`src/onescience/models/esen/esen_dens.py:237`

# key_dependencies

相关源码可见外部导入 `e3nn`、`torch`。

OneScience 内部导入包括 `onescience.models.UMA`、`onescience.modules.func_utils`、`onescience.modules.layer`、`onescience.utils.uma`。

相关组件原语为 `matchem.components.esen-layers`。

# common_modification_points

修改任务头后检查图字段、模型读出和梯度开关。使用 DeNS 分支时与常规模型分开评估。

- `eSEN_Backbone.forward` 调用的对象成员包括 `generate_graph`、`get_rotmat_and_wigner`、`sphere_embedding`、`distance_expansion`、`source_embedding`、`target_embedding`、`edge_degree_embedding`、`blocks[i]`、`norm`。`src/onescience/models/esen/esen.py:230`
- `MLP_EFS_Head.forward` 调用的对象成员包括 `energy_block`。`src/onescience/models/esen/esen.py:424`
- `MLP_Energy_Head.forward` 调用的对象成员包括 `energy_block`。`src/onescience/models/esen/esen.py:482`

# implementation_risks

选头时检查力由能量梯度还是独立头给出。周期体系核对图偏移、单位与应力定义。

- `eSEN_DeNS_Backbone.forward` 断言 `hasattr(data_dict, 'forces')`。`src/onescience/models/esen/esen_dens.py:237`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.esen`。

- `src/onescience/models/esen/esen.py`
- `src/onescience/models/esen/esen_dens.py`

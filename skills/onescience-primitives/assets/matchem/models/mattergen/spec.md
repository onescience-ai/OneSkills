# architecture_overview

CrystalGenerator 编排周期晶体扩散生成，GemNetT 去噪器处理晶体结构，adapter 接入性质条件。

`GemNetTDenoiser` 的成员中，`noise_level_encoding` 对应 `NoiseLevelEncoding`、`fc_atom` 对应 `nn.Linear`。`src/onescience/models/mattergen/denoiser.py:170`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `GemNetTDenoiser` 的构造或函数参数包括 `hidden_dim=512`、`atom_type_diffusion=['mask', 'uniform'][0]`、`property_embeddings=None`、`property_embeddings_adapt=None`、`element_mask_func=None`、`gemnet`、`denoise_atom_types=True`。`src/onescience/models/mattergen/denoiser.py:170`
- `GemNetTAdapter` 的构造或函数参数包括 `property_embeddings_adapt`。`src/onescience/models/mattergen/adapter.py:20`

# architecture_structure

CrystalGenerator 组织周期晶体生成流程，GemNetT 去噪器更新结构表征；适配器接入可选性质条件。

- `GemNetTDenoiser` 的构造成员包括 `noise_level_encoding`（`NoiseLevelEncoding`）、`fc_atom`（`nn.Linear`）。`src/onescience/models/mattergen/denoiser.py:170`

# input_schema

晶体生成配置与可选性质条件。

- `CrystalGenerator.generate` 的形参包括 `batch_size`、`num_batches`、`target_compositions_dict`、`output_dir`。`src/onescience/models/mattergen/generator.py:351`
- `GemNetTDenoiser.forward` `x` 中直接读取 `pos`、`cell`、`atomic_numbers`、`num_atoms`。`src/onescience/models/mattergen/denoiser.py:212`
- `GemNetTAdapter.forward` `x` 中直接读取 `pos`、`cell`、`atomic_numbers`、`num_atoms`。`src/onescience/models/mattergen/adapter.py:48`

# output_schema

CrystalGenerator.generate 返回生成结构集合。

- `CrystalGenerator.generate` 的源码返回分支包括 `generated_structures`。`src/onescience/models/mattergen/generator.py:351`

# shape_transformations

原子表示及周期晶胞沿采样步骤更新，再整理成生成结构。

- `GemNetTDenoiser.forward` 中 `z_per_crystal` 取 `torch.cat([z_per_crystal, property_embedding_values], dim=-1)`。`src/onescience/models/mattergen/denoiser.py:212`
- `GemNetTAdapter.forward` 中 `z_per_crystal` 取 `torch.cat([z_per_crystal, conditions_base_model], dim=-1)`，`conditions_adapt_mask_dict[cond_field]` 取 `torch.ones_like(x['num_atoms'], dtype=torch.bool).reshape(-1, 1)`。`src/onescience/models/mattergen/adapter.py:48`

# key_dependencies

相关源码可见外部导入 `ase`、`hydra`、`omegaconf`、`pymatgen`、`torch`、`tqdm`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.models.mattergen`、`onescience.modules.embedding`。

相关组件原语为 `matchem.components.mattergen-layers`。

# common_modification_points

改变性质条件时核对权重支持的条件字段和归一化。结果按独立的有效结构标准验收。

- `CrystalGenerator.generate` 调用的对象成员包括 `load_sampling_config`、`get_condition_loader`。`src/onescience/models/mattergen/generator.py:351`
- `GemNetTDenoiser.forward` 调用的对象成员包括 `noise_level_encoding`、`gemnet`、`fc_atom`。`src/onescience/models/mattergen/denoiser.py:212`
- `GemNetTAdapter.forward` 调用的对象成员包括 `noise_level_encoding`、`gemnet`、`fc_atom`。`src/onescience/models/mattergen/adapter.py:48`

# implementation_risks

每套权重和采样配置规定支持的条件。核对生成结构的晶胞、周期性和有效性。

- `CrystalGenerator.generate` 断言 `batch_size is not None`。`src/onescience/models/mattergen/generator.py:351`
- `CrystalGenerator.generate` 断言 `num_batches is not None`。`src/onescience/models/mattergen/generator.py:351`
- `GemNetTAdapter` 构造阶段断言 `all([k not in self.property_embeddings.keys() for k in self.property_embeddings_adapt.keys()])`。`src/onescience/models/mattergen/adapter.py:20`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.mattergen`。

- `src/onescience/models/mattergen/generator.py`
- `src/onescience/models/mattergen/denoiser.py`
- `src/onescience/models/mattergen/adapter.py`

# component_info

为坐标、时间步、随机 mask 和场值构建嵌入。

实现入口包括 `CalendarTimeEncoding`, `FourierPosEmbedding`, `replace_use_unconditional_embedding`, `get_use_unconditional_embedding`, `tensor_is_not_nan`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

核对输入坐标单位和时间尺度，在同一 token 布局下检查输出宽度及 mask 对齐。

- `CalendarTimeEncoding.forward` 调用的对象成员包括 `periods.numel`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`
- `FourierPosEmbedding.forward` 调用的对象成员包括 `embed`。`src/onescience/modules/embedding/fourier_pos_embedding.py:31`
- `OneEmbedding.forward` 调用的对象成员包括 `embedder`。`src/onescience/modules/embedding/oneembedding.py:92`
- `RandomTokenMasking.forward` 调用的对象成员包括 `_ratio`。`src/onescience/modules/embedding/random_masking.py:37`
- `SOAPEmbedding.forward` 调用的对象成员包括 `_descriptor.create`。`src/onescience/modules/embedding/soap.py:58`
- `TimestepEmbedder.__call__` 调用的对象成员包括 `timestep_embedding`。`src/onescience/modules/embedding/timestepembedder.py:13`
- `WavelengthEncoder.forward` 调用的对象成员包括 `projection`、`features`。`src/onescience/modules/embedding/wavelength_embedding.py:35`

# input_schema

按实现提供坐标、时间、掩码、网格或观测点及其场值。

- `CalendarTimeEncoding.forward` 的形参包括 `fields`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`
- `FourierPosEmbedding.forward` 的形参包括 `mesh_pos`、`clusters`、`cluster_mask`。`src/onescience/modules/embedding/fourier_pos_embedding.py:31`
- `replace_use_unconditional_embedding` 的形参包括 `batch`、`use_unconditional_embedding`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:18`
- `get_use_unconditional_embedding` `batch` 中直接读取 `num_atoms`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:54`
- `tensor_is_not_nan` 的形参包括 `x`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:80`
- `RandomTokenMasking.forward` 的形参包括 `tokens`、`mask_ratio`、`generator`。`src/onescience/modules/embedding/random_masking.py:37`
- `SetConv.forward` 的形参包括 `coordinates`、`values`、`query`、`mask`。`src/onescience/modules/embedding/setconv.py:50`
- `SOAPEmbedding.forward` 的形参包括 `atoms`、`centers`。`src/onescience/modules/embedding/soap.py:58`
- `TimestepEmbedder.__call__` 的形参包括 `t`。`src/onescience/modules/embedding/timestepembedder.py:13`

# output_schema

供主干使用的嵌入或采样表征。

- `CalendarTimeEncoding.forward` 的源码返回分支包括 `(encoded * present.unsqueeze(-1)).flatten(-2)`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`
- `FourierPosEmbedding.forward` 的源码返回分支包括 元组 `(nodes_embedding, self.embed(clusters_centers))`。`src/onescience/modules/embedding/fourier_pos_embedding.py:31`
- `replace_use_unconditional_embedding` 的源码返回分支包括 `batch.replace(**{_USE_UNCONDITIONAL_EMBEDDING: existing_use_unconditional_embedding})`、`batch.replace(**{_USE_UNCONDITIONAL_EMBEDDING: use_unconditional_embedding})`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:18`
- `get_use_unconditional_embedding` 的源码返回分支包括 `batch[_USE_UNCONDITIONAL_EMBEDDING][cond_field]`、`torch.ones_like(batch['num_atoms'], dtype=torch.bool).reshape(-1, 1)`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:54`
- `tensor_is_not_nan` 的源码返回分支包括 `torch.all(torch.reshape(torch.logical_not(torch.isnan(x)), (x.shape[0], -1)), dim=1)`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:80`
- `OneEmbedding.forward` 的源码返回分支包括 `self.embedder(*args, **kwargs)`。`src/onescience/modules/embedding/oneembedding.py:92`
- `RandomTokenMasking.forward` 的源码返回分支包括 元组 `(visible, mask.gather(1, ids_restore), ids_restore)`。`src/onescience/modules/embedding/random_masking.py:37`
- `SetConv.forward` 的源码返回分支包括 元组 `(values.new_zeros(*shape, values.shape[-1]), values.new_zeros(*shape, 1))`、元组 `(torch.cat(features, 1), torch.cat(densities, 1))`。`src/onescience/modules/embedding/setconv.py:50`
- `SOAPEmbedding.forward` 的源码返回分支包括 `torch.from_numpy(values)`。`src/onescience/modules/embedding/soap.py:58`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `CalendarTimeEncoding` 的构造或函数参数包括 `periods=(12.0, 366.0, 24.0)`、`offsets=(1.0, 1.0, 0.0)`、`harmonics=1`。`src/onescience/modules/embedding/calendar_time_encoding.py:16`
- `FourierPosEmbedding` 的构造或函数参数包括 `pos_start`、`pos_length`。`src/onescience/modules/embedding/fourier_pos_embedding.py:4`
- `replace_use_unconditional_embedding` 的构造或函数参数包括 `use_unconditional_embedding`、`batch`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:18`
- `get_use_unconditional_embedding` 的构造或函数参数包括 `batch`、`cond_field`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:54`
- `tensor_is_not_nan` 的构造或函数参数包括 `x`。`src/onescience/modules/embedding/mattergen_property_embeddings.py:80`
- `OneEmbedding` 的构造或函数参数包括 `style`。`src/onescience/modules/embedding/oneembedding.py:64`
- `RandomTokenMasking` 的构造或函数参数包括 `mask_ratio=0.75`。`src/onescience/modules/embedding/random_masking.py:9`
- `SetConv` 的构造或函数参数包括 `length_scale=1.0`、`query_chunk_size=1024`。`src/onescience/modules/embedding/setconv.py:20`
- `SOAPEmbedding` 的构造或函数参数包括 `periodic=True`、`dtype='float32'`、`species`、`r_cut`、`n_max`、`l_max`、`sigma=1.0`、`average='off'`。`src/onescience/modules/embedding/soap.py:13`
- `WavelengthEncoder` 的构造或函数参数包括 `dim=32`、`num_frequencies=16`。`src/onescience/modules/embedding/wavelength_embedding.py:19`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.models.mattergen`、`onescience.modules._lazy`。

# usage_and_risks

归一化和 token 布局由模型定义。替换时间嵌入前核对物理时间单位。

- `CalendarTimeEncoding` 构造阶段条件 `isinstance(harmonics, bool) or not isinstance(harmonics, int) or harmonics < 1` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/calendar_time_encoding.py:16`
- `CalendarTimeEncoding.forward` 条件 `fields.ndim < 1 or fields.shape[-1] != self.periods.numel()` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`
- `CalendarTimeEncoding.forward` 条件 `torch.isinf(fields).any()` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`
- `RandomTokenMasking.forward` 条件 `tokens.ndim != 3 or tokens.shape[1] < 1 or tokens.shape[2] < 1` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/random_masking.py:37`
- `SetConv` 构造阶段条件 `not math.isfinite(length_scale) or length_scale <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/setconv.py:20`
- `SetConv` 构造阶段条件 `isinstance(query_chunk_size, bool) or not isinstance(query_chunk_size, int) or query_chunk_size < 1` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/setconv.py:20`
- `SetConv.forward` 条件 `mask.shape != coordinates.shape[:2] or mask.dtype != torch.bool or mask.device != coordinates.device` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/setconv.py:50`
- `WavelengthEncoder` 构造阶段条件 `isinstance(dim, bool) or not isinstance(dim, int) or dim < 1` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/wavelength_embedding.py:19`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.embedding-components`。

- `src/onescience/modules/embedding/calendar_time_encoding.py`
- `src/onescience/modules/embedding/fourier_pos_embedding.py`
- `src/onescience/modules/embedding/mattergen_property_embeddings.py`
- `src/onescience/modules/embedding/oneembedding.py`
- `src/onescience/modules/embedding/random_masking.py`
- `src/onescience/modules/embedding/setconv.py`
- `src/onescience/modules/embedding/soap.py`
- `src/onescience/modules/embedding/timestepembedder.py`
- `src/onescience/modules/embedding/wavelength_embedding.py`

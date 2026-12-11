# architecture_overview

通过 Batch 接收地表、高空和静态变量，使用多层 Perceiver 编解码器与 3D Swin 主干推进天气场。

`AuroraOneScience` 的成员中，`network` 对应 `AuroraSmallPretrained`、`network` 对应 `AuroraPretrained`。`src/onescience/models/aurora/aurora.py:162`

# parameter_scale

模型类型、气压层和空间分辨率共同决定 token 数，不同变体使用各自的配置。

- `AuroraOneScience` 的构造或函数参数包括 `channel_order=DEFAULT_ERA5_CHANNEL_ORDER`、`variant='small'`、`static_path=None`、`atmos_levels=AURORA_LEVELS`、`checkpoint_path=None`、`load_checkpoint=False`、`checkpoint_strict=True`、`network_kwargs=None`。`src/onescience/models/aurora/aurora.py:162`
- `build_aurora_model` 的构造或函数参数包括 `config`、`project_root=None`、`load_pretrained=False`。`src/onescience/models/aurora/aurora.py:408`
- `Aurora` 的构造或函数参数包括 `window_size=(2, 6, 12)`、`encoder_depths=(6, 10, 8)`、`encoder_num_heads=(8, 16, 32)`、`decoder_depths=(8, 10, 6)`、`decoder_num_heads=(32, 16, 8)`、`patch_size=4`、`embed_dim=512`、`num_heads=16`、`enc_depth=1`。`src/onescience/models/aurora/aurora_network.py:46`

# architecture_structure

Perceiver 编码多变量 Batch，Swin 3D 主干更新潜在特征，Perceiver 解码并恢复地表和高空场。

- `AuroraOneScience` 的构造成员包括 `network`（`AuroraSmallPretrained`）、`network`（`AuroraPretrained`）。`src/onescience/models/aurora/aurora.py:162`
- `Aurora` 的构造成员包括 `encoder`（`Perceiver3DEncoder`）、`backbone`（`Swin3DTransformerBackbone`）、`decoder`（`Perceiver3DDecoder`）。`src/onescience/models/aurora/aurora_network.py:46`

# input_schema

Batch 包含地表变量、高空变量、静态场和坐标、气压层及预报时间元数据。

- `AuroraOneScience.forward` 的形参包括 `inputs`、`times`、`static_vars`、`lat`、`lon`、`return_batch`。`src/onescience/models/aurora/aurora.py:373`
- `build_aurora_model` `config` 中直接读取 `model`、`data`。`src/onescience/models/aurora/aurora.py:408`
- `Aurora.forward` 的形参包括 `batch`、`lead_times`。`src/onescience/models/aurora/aurora_network.py:342`

# output_schema

返回续推后的 Batch，保留变量结构和相应时间元数据。

- `AuroraOneScience.forward` 的源码返回分支包括 `prediction if return_batch else self.batch_to_tensor(prediction)`。`src/onescience/models/aurora/aurora.py:373`
- `Aurora.forward` 的源码返回分支包括 `pred`。`src/onescience/models/aurora/aurora_network.py:342`

# shape_transformations

地表与高空变量进行分组编码。输出由解码器恢复对应变量布局并重新组成 Batch。

# key_dependencies

相关源码可见外部导入 `huggingface_hub`、`numpy`、`scipy`、`torch`。

# common_modification_points

更改变量或压力层前核对嵌入、标准化和解码读出是否同时支持。更改 rollout 步数时额外比较一步与闭环结果。

- `AuroraOneScience.forward` 调用的对象成员包括 `tensor_to_batch`、`network`、`batch_to_tensor`。`src/onescience/models/aurora/aurora.py:373`
- `Aurora.forward` 调用的对象成员包括 `batch_transform_hook`、`parameters`、`_pre_norm_hook`、`_pre_encoder_hook`、`timestep.total_seconds`、`encoder`、`backbone`、`decoder`、`_post_decoder_hook`。`src/onescience/models/aurora/aurora_network.py:342`

# implementation_risks

输入变量、气压层、历史帧和坐标来自同一批次契约。逐步预报时保留批次元数据与时间推进。

- `AuroraOneScience` 构造阶段条件 `self.channel_order != DEFAULT_ERA5_CHANNEL_ORDER` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:162`
- `AuroraOneScience` 构造阶段条件 `self.atmos_levels != AURORA_LEVELS` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:162`
- `AuroraOneScience` 构造阶段条件 `checkpoint_path is None` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:162`
- `build_aurora_model` 条件 `profile_class not in class_variants` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora.py:408`
- `Aurora.forward` 条件 `lead_times is None` 成立时抛出 `ValueError`。`src/onescience/models/aurora/aurora_network.py:342`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.aurora`。

- `src/onescience/models/aurora/aurora.py`
- `src/onescience/models/aurora/aurora_network.py`
- `src/onescience/models/aurora/aurora_batch.py`

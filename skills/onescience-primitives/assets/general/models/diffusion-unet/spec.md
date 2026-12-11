# architecture_overview

提供 Song、Dhariwal U-Net 和 VP、VE、iDDPM、EDM 等扩散预条件包装，支持条件或超分辨率变体。

`SongUNet` 的成员中，`map_layer0` 对应 `Linear`、`map_layer1` 对应 `Linear`。`src/onescience/models/diffusion/song_unet.py:45`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `SongUNet` 的构造或函数参数包括 `in_channels`、`out_channels`、`label_dim=0`、`augment_dim=0`、`model_channels=128`、`channel_mult=[1, 2, 2, 2]`、`channel_mult_emb=4`、`dropout=0.1`、`label_dropout=0.0`。`src/onescience/models/diffusion/song_unet.py:45`
- `SongUNetPosEmbd` 的构造或函数参数包括 `in_channels`、`out_channels`、`label_dim=0`、`augment_dim=0`、`model_channels=128`、`channel_mult=[1, 2, 2, 2, 2]`、`channel_mult_emb=4`、`dropout=0.13`、`label_dropout=0.0`。`src/onescience/models/diffusion/song_unet.py:383`
- `DhariwalUNet` 的构造或函数参数包括 `in_channels`、`out_channels`、`label_dim=0`、`augment_dim=0`、`model_channels=192`、`channel_mult=[1, 2, 3, 4]`、`channel_mult_emb=4`、`dropout=0.1`、`label_dropout=0.0`。`src/onescience/models/diffusion/dhariwal_unet.py:42`
- `VPPrecond` 的构造或函数参数包括 `img_channels`、`label_dim=0`、`model_type='SongUNet'`、`img_resolution`、`use_fp16=False`、`beta_d=19.9`、`beta_min=0.1`、`M=1000`、`epsilon_t=1e-05`。`src/onescience/models/diffusion/preconditioning.py:42`
- `VEPrecond` 的构造或函数参数包括 `img_channels`、`label_dim=0`、`model_type='SongUNet'`、`img_resolution`、`use_fp16=False`、`sigma_min=0.02`、`sigma_max=100.0`。`src/onescience/models/diffusion/preconditioning.py:225`

# architecture_structure

Song 或 Dhariwal U-Net 处理带噪空间特征，预条件层按选定噪声标度调整输入和输出。

- `SongUNet` 的构造成员包括 `map_layer0`（`Linear`）、`map_layer1`（`Linear`）。`src/onescience/models/diffusion/song_unet.py:45`
- `DhariwalUNet` 的构造成员包括 `map_noise`（`PositionalEmbedding`）、`map_layer0`（`Linear`）、`map_layer1`（`Linear`）、`out_norm`（`GroupNorm`）、`out_conv`（`Conv2d`）。`src/onescience/models/diffusion/dhariwal_unet.py:42`
- `VPPrecond` 的构造成员包括 `model`（`model_class`）。`src/onescience/models/diffusion/preconditioning.py:42`
- `VEPrecond` 的构造成员包括 `model`（`model_class`）。`src/onescience/models/diffusion/preconditioning.py:225`
- `iDDPMPrecond` 的构造成员包括 `model`（`model_class`）。`src/onescience/models/diffusion/preconditioning.py:354`

# input_schema

噪声张量、与预条件接口匹配的时间或 sigma，以及所选分支的条件输入。

- `SongUNet.forward` 的形参包括 `x`、`noise_labels`、`class_labels`、`global_index`、`augment_labels`。`src/onescience/models/diffusion/song_unet.py:310`
- `SongUNetPosEmbd.forward` 的形参包括 `x`、`noise_labels`、`class_labels`、`global_index`、`augment_labels`。`src/onescience/models/diffusion/song_unet.py:505`
- `DhariwalUNet.forward` 的形参包括 `x`、`noise_labels`、`class_labels`、`augment_labels`。`src/onescience/models/diffusion/dhariwal_unet.py:215`
- `VPPrecond.forward` 的形参包括 `x`、`sigma`、`class_labels`、`force_fp32`。`src/onescience/models/diffusion/preconditioning.py:109`
- `VEPrecond.forward` 的形参包括 `x`、`sigma`、`class_labels`、`force_fp32`。`src/onescience/models/diffusion/preconditioning.py:282`
- `iDDPMPrecond.forward` 的形参包括 `x`、`sigma`、`class_labels`、`force_fp32`。`src/onescience/models/diffusion/preconditioning.py:426`

# output_schema

预测网络输出或经预条件合成的场，语义由包装器决定。

- `SongUNet.forward` 的源码返回分支包括 `aux`。`src/onescience/models/diffusion/song_unet.py:310`
- `SongUNetPosEmbd.forward` 的源码返回分支包括 `super().forward(x, noise_labels, class_labels, augment_labels)`。`src/onescience/models/diffusion/song_unet.py:505`
- `DhariwalUNet.forward` 的源码返回分支包括 `x`。`src/onescience/models/diffusion/dhariwal_unet.py:215`
- `VPPrecond.forward` 的源码返回分支包括 `D_x`。`src/onescience/models/diffusion/preconditioning.py:109`
- `VEPrecond.forward` 的源码返回分支包括 `D_x`。`src/onescience/models/diffusion/preconditioning.py:282`
- `iDDPMPrecond.forward` 的源码返回分支包括 `D_x`。`src/onescience/models/diffusion/preconditioning.py:426`

# shape_transformations

噪声尺度通过嵌入进入各层，网格输入经过多尺度下采样和恢复。条件分支遵循对应包装类的拼接约定。

- `SongUNet.forward` 中 `emb` 取 `emb.reshape(emb.shape[0], 2, -1).flip(1).reshape(*emb.shape)`，`x` 取 `torch.cat([x, skips.pop()], dim=1)`。`src/onescience/models/diffusion/song_unet.py:310`
- `SongUNetPosEmbd.forward` 中 `x` 取 `torch.cat((x, selected_pos_embd), dim=1)`。`src/onescience/models/diffusion/song_unet.py:505`
- `DhariwalUNet.forward` 中 `x` 取 `torch.cat([x, skips.pop()], dim=1)`。`src/onescience/models/diffusion/dhariwal_unet.py:215`
- `VPPrecond.forward` 中 `sigma` 取 `sigma.to(torch.float32).reshape(-1, 1, 1, 1)`。`src/onescience/models/diffusion/preconditioning.py:109`
- `VEPrecond.forward` 中 `sigma` 取 `sigma.to(torch.float32).reshape(-1, 1, 1, 1)`。`src/onescience/models/diffusion/preconditioning.py:282`

# key_dependencies

相关源码可见外部导入 `numpy`、`nvtx`、`torch`。

OneScience 内部导入包括 `onescience.models.diffusion`、`onescience.models.meta`、`onescience.models.module`。

# common_modification_points

替换主干或采样器前先保存训练所用的时间、噪声和输出参数化。更改条件图像分辨率时重新校对拼接。

- `SongUNet.forward` 调用的对象成员包括 `map_noise`、`map_label`、`map_augment`、`map_layer0`、`map_layer1`。`src/onescience/models/diffusion/song_unet.py:310`
- `SongUNetPosEmbd.forward` 调用的对象成员包括 `positional_embedding_indexing`。`src/onescience/models/diffusion/song_unet.py:505`
- `DhariwalUNet.forward` 调用的对象成员包括 `map_noise`、`map_augment`、`map_layer0`、`map_layer1`、`map_label`、`enc.values`、`dec.values`、`out_conv`、`out_norm`。`src/onescience/models/diffusion/dhariwal_unet.py:215`

# implementation_risks

噪声标度、网络输出含义和采样器必须由同一参数化约定。核对 sigma 范围和条件通道。

- `SongUNet` 构造阶段条件 `embedding_type not in valid_embedding_types` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/song_unet.py:45`
- `SongUNet` 构造阶段条件 `encoder_type not in valid_encoder_types` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/song_unet.py:45`
- `SongUNet` 构造阶段条件 `decoder_type not in valid_decoder_types` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/song_unet.py:45`
- `VPPrecond.forward` 条件 `F_x.dtype != dtype and (not torch.is_autocast_enabled())` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/preconditioning.py:109`
- `VEPrecond.forward` 条件 `F_x.dtype != dtype and (not torch.is_autocast_enabled())` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/preconditioning.py:282`
- `iDDPMPrecond.forward` 条件 `F_x.dtype != dtype and (not torch.is_autocast_enabled())` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/preconditioning.py:426`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.models.diffusion-unet`。

- `src/onescience/models/diffusion/song_unet.py`
- `src/onescience/models/diffusion/dhariwal_unet.py`
- `src/onescience/models/diffusion/preconditioning.py`

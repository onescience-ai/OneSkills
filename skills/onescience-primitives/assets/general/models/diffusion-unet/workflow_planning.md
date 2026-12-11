# description

提供 Song、Dhariwal U-Net 和 VP、VE、iDDPM、EDM 等扩散预条件包装，支持条件或超分辨率变体。

# when_to_use

按现有训练权重选择 Song、Dhariwal 主干及其对应预条件。条件和超分辨率入口应使用配套尺度。

# inputs

噪声张量、与预条件接口匹配的时间或 sigma，以及所选分支的条件输入。

`SongUNet.forward` 的形参包括 `x`、`noise_labels`、`class_labels`、`global_index`、`augment_labels`。`src/onescience/models/diffusion/song_unet.py:310`

# outputs

预测网络输出或经预条件合成的场，语义由包装器决定。

`SongUNet.forward` 的源码返回分支包括 `aux`。`src/onescience/models/diffusion/song_unet.py:310`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 按现有权重的训练噪声约定选 VP、VE、iDDPM 或 EDM，再匹配相应采样器，校验条件通道。
3. 在相同形状下验证一次去噪的输出和 sigma 广播。对比采样器时固定噪声定义、条件和随机种子。

# constraints

噪声标度、网络输出含义和采样器必须由同一参数化约定。核对 sigma 范围和条件通道。

- `SongUNet` 构造阶段条件 `embedding_type not in valid_embedding_types` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/song_unet.py:45`
- `SongUNet` 构造阶段条件 `encoder_type not in valid_encoder_types` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/song_unet.py:45`
- `SongUNet` 构造阶段条件 `decoder_type not in valid_decoder_types` 成立时抛出 `ValueError`。`src/onescience/models/diffusion/song_unet.py:45`

# next_phase_recommendation

替换主干或采样器前先保存训练所用的时间、噪声和输出参数化。更改条件图像分辨率时重新校对拼接。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`SongUNet.forward` 的形参包括 `x`、`noise_labels`、`class_labels`、`global_index`、`augment_labels`。`src/onescience/models/diffusion/song_unet.py:310`

# component_info

注意力实现包括标准多头、线性、Nyström、窗口、通道注意力和加速封装。

实现入口包括 `ChannelAttention2d`, `SpatialAttention2d`, `CBAM`, `CuboidAttention`, `EarthAttention2D`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按全局、窗口、地球网格或近似注意力挑选模块。用有 mask 的同一输入验证输出形状和数值。

- `ChannelAttention2d.forward` 调用的对象成员包括 `projection`、`average_pool`、`maximum_pool`。`src/onescience/modules/attention/cbam.py:32`
- `SpatialAttention2d.forward` 调用的对象成员包括 `projection(descriptors).sigmoid`、`projection`。`src/onescience/modules/attention/cbam.py:52`
- `CBAM.forward` 调用的对象成员包括 `spatial`、`channel`。`src/onescience/modules/attention/cbam.py:81`
- `CuboidAttention.forward` 调用的对象成员包括 `attention`。`src/onescience/modules/attention/cuboid_attention.py:74`
- `EarthAttention2D.forward` 调用的对象成员包括 `qkv`、`softmax`、`attn_drop`、`proj`、`proj_drop`。`src/onescience/modules/attention/earthattention2d.py:98`
- `EarthAttention3D.forward` 调用的对象成员包括 `qkv`、`softmax`、`attn_drop`、`proj`、`proj_drop`。`src/onescience/modules/attention/earthattention3d.py:103`
- `EarthDistributedAttention3D.forward` 调用的对象成员包括 `qkv`、`attn_drop`、`proj`、`proj_drop`。`src/onescience/modules/attention/earthdistributedattention3d.py:140`

# input_schema

序列或网格 token 和该实现定义的掩码。通道注意力接收卷积布局。

- `ChannelAttention2d.forward` 的形参包括 `x`。`src/onescience/modules/attention/cbam.py:32`
- `SpatialAttention2d.forward` 的形参包括 `x`。`src/onescience/modules/attention/cbam.py:52`
- `CBAM.forward` 的形参包括 `x`。`src/onescience/modules/attention/cbam.py:81`
- `CuboidAttention.forward` 的形参包括 `x`、`valid_mask`。`src/onescience/modules/attention/cuboid_attention.py:74`
- `EarthAttention2D.forward` 的形参包括 `x`、`mask`。`src/onescience/modules/attention/earthattention2d.py:98`
- `EarthAttention3D.forward` 的形参包括 `x`、`mask`。`src/onescience/modules/attention/earthattention3d.py:103`
- `EarthDistributedAttention3D.forward` 的形参包括 `x`、`mask`。`src/onescience/modules/attention/earthdistributedattention3d.py:140`
- `FactAttention2D.forward` 的形参包括 `x`。`src/onescience/modules/attention/factattention.py:119`
- `FactAttention3D.forward` 的形参包括 `x`。`src/onescience/modules/attention/factattention.py:198`

# output_schema

更新后的特征或注意力权重，取决于所选算子。

- `ChannelAttention2d.forward` 的源码返回分支包括 `x * gates.sigmoid()`。`src/onescience/modules/attention/cbam.py:32`
- `SpatialAttention2d.forward` 的源码返回分支包括 `x * self.projection(descriptors).sigmoid()`。`src/onescience/modules/attention/cbam.py:52`
- `CBAM.forward` 的源码返回分支包括 `self.spatial(self.channel(x))`。`src/onescience/modules/attention/cbam.py:81`
- `CuboidAttention.forward` 的源码返回分支包括 `out[:, st:st + x.shape[1], sh:sh + x.shape[2], sw:sw + x.shape[3]]`。`src/onescience/modules/attention/cuboid_attention.py:74`
- `EarthAttention2D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/attention/earthattention2d.py:98`
- `EarthAttention3D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/attention/earthattention3d.py:103`
- `EarthDistributedAttention3D.forward` 的源码返回分支包括 `out`。`src/onescience/modules/attention/earthdistributedattention3d.py:140`
- `FactAttention2D.forward` 的源码返回分支包括 `self.to_out(res)`。`src/onescience/modules/attention/factattention.py:119`
- `FactAttention3D.forward` 的源码返回分支包括 `self.to_out(res)`。`src/onescience/modules/attention/factattention.py:198`

# parameters

根据实现指定维度、头数、窗口或切片大小。掩码与 padding 的语义由具体实现定义。

- `ChannelAttention2d` 的构造或函数参数包括 `channels`、`reduction_ratio=16`。`src/onescience/modules/attention/cbam.py:12`
- `SpatialAttention2d` 的构造或函数参数包括 `kernel_size=7`。`src/onescience/modules/attention/cbam.py:40`
- `CBAM` 的构造或函数参数包括 `channels`、`reduction_ratio=16`、`spatial_kernel_size=7`。`src/onescience/modules/attention/cbam.py:61`
- `CuboidAttention` 的构造或函数参数包括 `dim`、`num_heads`、`cuboid_size=(2, 4, 4)`、`shift_size=(0, 0, 0)`、`dropout=0.0`、`strategy=('local', 'local', 'local')`。`src/onescience/modules/attention/cuboid_attention.py:40`
- `EarthAttention2D` 的构造或函数参数包括 `dim`、`window_size`、`num_heads`、`qk_scale=None`、`input_resolution`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`。`src/onescience/modules/attention/earthattention2d.py:10`
- `EarthAttention3D` 的构造或函数参数包括 `dim`、`window_size`、`num_heads`、`qk_scale=None`、`input_resolution`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`。`src/onescience/modules/attention/earthattention3d.py:10`
- `EarthDistributedAttention3D` 的构造或函数参数包括 `dim`、`window_size`、`num_heads`、`qk_scale=None`、`input_resolution`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`、`config=None`。`src/onescience/modules/attention/earthdistributedattention3d.py:12`
- `FactAttention2D` 的构造或函数参数包括 `dim`、`heads=8`、`dim_head=64`、`dropout=0.0`、`shapelist=None`。`src/onescience/modules/attention/factattention.py:61`
- `FactAttention3D` 的构造或函数参数包括 `dim`、`heads=8`、`dim_head=64`、`dropout=0.0`、`shapelist=None`。`src/onescience/modules/attention/factattention.py:140`
- `FlashAttention` 的构造或函数参数包括 `dim`、`heads=8`、`dim_head=64`、`dropout=0.0`、`scale=None`、`query_chunk_size=None`、`is_causal=False`。`src/onescience/modules/attention/flashattention.py:7`

# key_dependencies

相关源码可见外部导入 `einops`、`timm`、`torch`。

OneScience 内部导入包括 `onescience.distributed.megatron`。

# usage_and_risks

按实现选择 token 轴、mask 及注意力返回形式。融合后端的可用性由设备和构建环境决定。

- `ChannelAttention2d.forward` 条件 `x.ndim != 4 or x.shape[1] != self.channels` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cbam.py:32`
- `SpatialAttention2d` 构造阶段条件 `kernel_size % 2 == 0` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cbam.py:40`
- `SpatialAttention2d.forward` 条件 `x.ndim != 4 or x.shape[1] < 1` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cbam.py:52`
- `CuboidAttention` 构造阶段条件 `any((isinstance(v, bool) or not isinstance(v, int) or v < 1 for v in (dim, num_heads))) or dim % num_heads` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cuboid_attention.py:40`
- `CuboidAttention` 构造阶段条件 `kind not in ('local', 'dilated')` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cuboid_attention.py:40`
- `CuboidAttention.forward` 条件 `x.ndim != 5 or x.shape[-1] != self.dim or min(x.shape) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cuboid_attention.py:74`
- `CuboidAttention.forward` 条件 `valid_mask.shape != x.shape[:-1] or valid_mask.dtype != torch.bool or valid_mask.device != x.device` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cuboid_attention.py:74`
- `EarthDistributedAttention3D` 构造阶段断言 `self.num_heads % self.tp_size == 0`。`src/onescience/modules/attention/earthdistributedattention3d.py:12`

同名称的 attention 参数不保证同义。窗口实现需匹配窗口切分与还原，物理注意力需匹配空间形状或点组织。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.attention-operators`。

- `src/onescience/modules/attention/cbam.py`
- `src/onescience/modules/attention/cuboid_attention.py`
- `src/onescience/modules/attention/earthattention2d.py`
- `src/onescience/modules/attention/earthattention3d.py`
- `src/onescience/modules/attention/earthdistributedattention3d.py`
- `src/onescience/modules/attention/factattention.py`
- `src/onescience/modules/attention/flashattention.py`
- `src/onescience/modules/attention/linearattention.py`
- `src/onescience/modules/attention/multiheadattention.py`
- `src/onescience/modules/attention/nystrom_attention.py`
- `src/onescience/modules/attention/physicsattention.py`
- `src/onescience/modules/attention/selfattention.py`
- `src/onescience/modules/attention/squeeze_excitation.py`
- `src/onescience/modules/attention/windowattention.py`

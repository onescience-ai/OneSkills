# component_info

谱块、窗口、物理注意力、状态和气象专用 Transformer 块。

实现入口包括 `NeuralSpectralBlock1D`, `NeuralSpectralBlock2D`, `NeuralSpectralBlock3D`, `SwinTransformerBlock`, `window_partition`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按空间维度和特征布局选择块，先验证掩码及窗口，再校验分区交接。

- `NeuralSpectralBlock1D.forward` 调用的对象成员包括 `latent_encoder_attn`、`get_basis`、`compl_mul2d`、`latent_decoder_attn`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:130`
- `NeuralSpectralBlock2D.forward` 调用的对象成员包括 `latent_encoder_attn`、`get_basis`、`compl_mul2d`、`latent_decoder_attn`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:289`
- `NeuralSpectralBlock3D.forward` 调用的对象成员包括 `latent_encoder_attn`、`get_basis`、`compl_mul2d`、`latent_decoder_attn`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:461`
- `SwinTransformerBlock.forward` 调用的对象成员包括 `norm1`、`attn`、`drop_path`、`mlp`、`norm2`。`src/onescience/modules/transformer/SwinTransformerBlock.py:156`
- `Transolver_block.forward` 调用的对象成员包括 `Attn`、`ln_1`、`mlp`、`ln_2`、`mlp2`、`ln_3`。`src/onescience/modules/transformer/Transolver_block.py:94`
- `EarthDistributedTransformer3DBlock.forward` 调用的对象成员包括 `norm1`、`pad`、`attn`、`drop_path`、`mlp`、`norm2`。`src/onescience/modules/transformer/earthdistributedtransformer3Dblock.py:166`
- `EarthTransformer2DBlock.forward` 调用的对象成员包括 `norm1`、`pad`、`attn`、`drop_path`、`mlp`、`norm2`。`src/onescience/modules/transformer/earthtransformer2Dblock.py:134`

# input_schema

序列、网格或点特征和具体块规定的窗口、mask 或条件。

- `NeuralSpectralBlock1D.forward` 的形参包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:130`
- `NeuralSpectralBlock2D.forward` 的形参包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:289`
- `NeuralSpectralBlock3D.forward` 的形参包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:461`
- `SwinTransformerBlock.forward` 的形参包括 `x`。`src/onescience/modules/transformer/SwinTransformerBlock.py:156`
- `window_partition` 的形参包括 `x`、`window_size`。`src/onescience/modules/transformer/SwinTransformerBlock.py:7`
- `window_reverse` 的形参包括 `windows`、`window_size`、`H`、`W`。`src/onescience/modules/transformer/SwinTransformerBlock.py:15`
- `Transolver_block.forward` 的形参包括 `fx`。`src/onescience/modules/transformer/Transolver_block.py:94`
- `EarthDistributedTransformer3DBlock.forward` 的形参包括 `x`。`src/onescience/modules/transformer/earthdistributedtransformer3Dblock.py:166`
- `EarthTransformer2DBlock.forward` 的形参包括 `x`。`src/onescience/modules/transformer/earthtransformer2Dblock.py:134`

# output_schema

更新后的 token 和部分块的辅助量。

- `NeuralSpectralBlock1D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:130`
- `NeuralSpectralBlock2D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:289`
- `NeuralSpectralBlock3D.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:461`
- `SwinTransformerBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/SwinTransformerBlock.py:156`
- `window_partition` 的源码返回分支包括 `windows`。`src/onescience/modules/transformer/SwinTransformerBlock.py:7`
- `window_reverse` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/SwinTransformerBlock.py:15`
- `Transolver_block.forward` 的源码返回分支包括 `self.mlp2(self.ln_3(fx))`、`fx`。`src/onescience/modules/transformer/Transolver_block.py:94`
- `EarthDistributedTransformer3DBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/earthdistributedtransformer3Dblock.py:166`
- `EarthTransformer2DBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/earthtransformer2Dblock.py:134`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `NeuralSpectralBlock1D` 的构造或函数参数包括 `width`、`patch_size=[3, 3]`、`n_heads=8`、`num_basis`、`num_token=4`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:13`
- `NeuralSpectralBlock2D` 的构造或函数参数包括 `width`、`patch_size=[3, 3]`、`n_heads=8`、`num_basis`、`num_token=4`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:171`
- `NeuralSpectralBlock3D` 的构造或函数参数包括 `width`、`patch_size=[8, 8, 4]`、`n_heads=8`、`num_basis`、`num_token=4`。`src/onescience/modules/transformer/Neural_Spectral_Block.py:342`
- `SwinTransformerBlock` 的构造或函数参数包括 `dim`、`num_heads`、`window_size=7`、`shift_size=0`、`qk_scale=None`、`act_layer=nn.GELU`、`norm_layer=nn.LayerNorm`、`input_resolution`、`mlp_ratio=4.0`。`src/onescience/modules/transformer/SwinTransformerBlock.py:23`
- `window_partition` 的构造或函数参数包括 `window_size`、`x`。`src/onescience/modules/transformer/SwinTransformerBlock.py:7`
- `window_reverse` 的构造或函数参数包括 `window_size`、`windows`、`H`、`W`。`src/onescience/modules/transformer/SwinTransformerBlock.py:15`
- `Transolver_block` 的构造或函数参数包括 `num_heads`、`hidden_dim`、`dropout`、`last_layer=False`、`out_dim=1`、`act='gelu'`、`mlp_ratio=4`、`slice_num=32`、`geotype='unstructured'`。`src/onescience/modules/transformer/Transolver_block.py:12`
- `EarthDistributedTransformer3DBlock` 的构造或函数参数包括 `dim`、`num_heads`、`window_size=None`、`shift_size=None`、`qk_scale=None`、`act_layer=nn.GELU`、`norm_layer=nn.LayerNorm`、`input_resolution`、`mlp_ratio=4.0`。`src/onescience/modules/transformer/earthdistributedtransformer3Dblock.py:12`
- `EarthTransformer2DBlock` 的构造或函数参数包括 `dim`、`num_heads`、`window_size=None`、`shift_size=None`、`qk_scale=None`、`act_layer=nn.GELU`、`norm_layer=nn.LayerNorm`、`input_resolution`、`mlp_ratio=4.0`。`src/onescience/modules/transformer/earthtransformer2Dblock.py:7`
- `EarthTransformer3DBlock` 的构造或函数参数包括 `dim`、`num_heads`、`window_size=None`、`shift_size=None`、`qk_scale=None`、`act_layer=nn.GELU`、`norm_layer=nn.LayerNorm`、`input_resolution`、`mlp_ratio=4.0`。`src/onescience/modules/transformer/earthtransformer3Dblock.py:8`

# key_dependencies

相关源码可见外部导入 `numpy`、`timm`、`torch`。

OneScience 内部导入包括 `onescience.distributed.megatron`、`onescience.modules.attention`、`onescience.modules.embedding`、`onescience.modules.mlp`。

# usage_and_risks

依照模块的序列布局构造 mask，并在分布式变体中对齐通信和窗口拆分。

- `SwinTransformerBlock` 构造阶段断言 `0 <= self.shift_size < self.window_size`。`src/onescience/modules/transformer/SwinTransformerBlock.py:23`
- `SwinTransformerBlock.forward` 断言 `L == H * W`。`src/onescience/modules/transformer/SwinTransformerBlock.py:156`
- `Transolver_block` 构造阶段条件 `geotype not in _GEOTYPE_TO_ATTN_STYLE` 成立时抛出 `ValueError`。`src/onescience/modules/transformer/Transolver_block.py:12`
- `psd_safe_cholesky` 条件 `torch.isnan(L).any()` 成立时抛出 `RuntimeError`。`src/onescience/modules/transformer/orthogonal_neural_block.py:7`
- `psd_safe_cholesky` 条件 `isnan.any()` 成立时抛出 `ValueError`。`src/onescience/modules/transformer/orthogonal_neural_block.py:7`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.transformer-blocks`。

- `src/onescience/modules/transformer/Neural_Spectral_Block.py`
- `src/onescience/modules/transformer/SwinTransformerBlock.py`
- `src/onescience/modules/transformer/Transolver_block.py`
- `src/onescience/modules/transformer/earthdistributedtransformer3Dblock.py`
- `src/onescience/modules/transformer/earthtransformer2Dblock.py`
- `src/onescience/modules/transformer/earthtransformer3Dblock.py`
- `src/onescience/modules/transformer/factformer_block.py`
- `src/onescience/modules/transformer/galerkin_transformer_block.py`
- `src/onescience/modules/transformer/gnot_transformer_block.py`
- `src/onescience/modules/transformer/orthogonal_neural_block.py`
- `src/onescience/modules/transformer/preln_transformer_block.py`
- `src/onescience/modules/transformer/statetransformer.py`

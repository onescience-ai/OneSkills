# component_info

Stormer 的变量与时间条件编码、Transformer、预测头和工具。

实现入口包括 `MemEffAttention`, `PatchEmbed`, `StormerWeatherEmbedding`, `StormerTimestepEmbedder`, `trunc_normal_`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

核对变量、patch 与时间单位，比较不同预报时效的输出。

- `MemEffAttention.forward` 调用的对象成员包括 `qkv`、`proj`、`proj_drop`。`src/onescience/modules/attention/stormerattention.py:83`
- `PatchEmbed.forward` 调用的对象成员包括 `proj`。`src/onescience/modules/embedding/stormerembedding.py:41`
- `StormerWeatherEmbedding.forward` 调用的对象成员包括 `get_var_ids`、`token_embeds[idx]`、`get_var_emb`、`aggregate_variables`。`src/onescience/modules/embedding/stormerembedding.py:162`
- `StormerTimestepEmbedder.forward` 调用的对象成员包括 `mlp`。`src/onescience/modules/embedding/stormertimestepembedder.py:22`
- `StormerFinalLayer.forward` 调用的对象成员包括 `adaLN_modulation(c).chunk`、`adaLN_modulation`、`norm_final`、`linear`。`src/onescience/modules/head/stormerhead.py:32`
- `StormerMlp.forward` 调用的对象成员包括 `fc1`、`act`、`drop`、`fc2`。`src/onescience/modules/mlp/stormermlp.py:32`
- `StormerBlock.forward` 调用的对象成员包括 `adaLN_modulation(c).chunk`、`adaLN_modulation`、`attn`、`norm1`、`mlp`、`norm2`。`src/onescience/modules/transformer/stormerblock.py:42`

# input_schema

天气 token、变量标识、lead time 或模型规定的条件。

- `MemEffAttention.forward` 的形参包括 `x`、`attn_bias`。`src/onescience/modules/attention/stormerattention.py:83`
- `PatchEmbed.forward` 的形参包括 `x`。`src/onescience/modules/embedding/stormerembedding.py:41`
- `StormerWeatherEmbedding.forward` 的形参包括 `x`、`variables`。`src/onescience/modules/embedding/stormerembedding.py:162`
- `StormerTimestepEmbedder.forward` 的形参包括 `t`。`src/onescience/modules/embedding/stormertimestepembedder.py:22`
- `trunc_normal_` 的形参包括 `tensor`、`std`。`src/onescience/modules/func_utils/stormer_utils.py:72`
- `modulate` 的形参包括 `x`、`shift`、`scale`。`src/onescience/modules/func_utils/stormer_utils.py:81`
- `get_1d_sincos_pos_embed_from_grid` 的形参包括 `embed_dim`、`pos`。`src/onescience/modules/func_utils/stormer_utils.py:90`
- `StormerFinalLayer.forward` 的形参包括 `x`、`c`。`src/onescience/modules/head/stormerhead.py:32`
- `StormerMlp.forward` 的形参包括 `x`。`src/onescience/modules/mlp/stormermlp.py:32`

# output_schema

变量嵌入、条件编码、Transformer 结果或预测头输出。

- `MemEffAttention.forward` 的源码返回分支包括 `x`。`src/onescience/modules/attention/stormerattention.py:83`
- `PatchEmbed.forward` 的源码返回分支包括 `x`。`src/onescience/modules/embedding/stormerembedding.py:41`
- `StormerWeatherEmbedding.forward` 的源码返回分支包括 `x`。`src/onescience/modules/embedding/stormerembedding.py:162`
- `StormerTimestepEmbedder.forward` 的源码返回分支包括 `self.mlp(t.unsqueeze(-1))`。`src/onescience/modules/embedding/stormertimestepembedder.py:22`
- `modulate` 的源码返回分支包括 `x * (1 + scale.unsqueeze(1)) + shift.unsqueeze(1)`。`src/onescience/modules/func_utils/stormer_utils.py:81`
- `get_1d_sincos_pos_embed_from_grid` 的源码返回分支包括 `emb`。`src/onescience/modules/func_utils/stormer_utils.py:90`
- `StormerFinalLayer.forward` 的源码返回分支包括 `x`。`src/onescience/modules/head/stormerhead.py:32`
- `StormerMlp.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/stormermlp.py:32`
- `StormerBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/stormerblock.py:42`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `MemEffAttention` 的构造或函数参数包括 `dim`、`num_heads=8`、`chunk_size=1024`、`qkv_bias=False`、`proj_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`。`src/onescience/modules/attention/stormerattention.py:46`
- `PatchEmbed` 的构造或函数参数包括 `patch_size=2`、`embed_dim=1024`、`in_chans=1`。`src/onescience/modules/embedding/stormerembedding.py:23`
- `StormerWeatherEmbedding` 的构造或函数参数包括 `img_size`、`patch_size=2`、`embed_dim=1024`、`num_heads=16`、`variables`。`src/onescience/modules/embedding/stormerembedding.py:48`
- `StormerTimestepEmbedder` 的构造或函数参数包括 `hidden_size`。`src/onescience/modules/embedding/stormertimestepembedder.py:11`
- `trunc_normal_` 的构造或函数参数包括 `tensor`、`std=0.02`。`src/onescience/modules/func_utils/stormer_utils.py:72`
- `modulate` 的构造或函数参数包括 `scale`、`x`、`shift`。`src/onescience/modules/func_utils/stormer_utils.py:81`
- `get_1d_sincos_pos_embed_from_grid` 的构造或函数参数包括 `embed_dim`、`pos`。`src/onescience/modules/func_utils/stormer_utils.py:90`
- `StormerFinalLayer` 的构造或函数参数包括 `hidden_size`、`patch_size`、`out_channels`。`src/onescience/modules/head/stormerhead.py:12`
- `StormerMlp` 的构造或函数参数包括 `in_features`、`hidden_features=None`、`out_features=None`、`act_layer=nn.GELU`、`drop=0.0`。`src/onescience/modules/mlp/stormermlp.py:11`
- `StormerBlock` 的构造或函数参数包括 `hidden_size`、`num_heads`、`mlp_ratio=4.0`。`src/onescience/modules/transformer/stormerblock.py:12`

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`。

OneScience 内部导入包括 `onescience.modules.attention`、`onescience.modules.func_utils`、`onescience.modules.mlp`。

# usage_and_risks

配对使用气象变量表、归一化、lead time 和模型网格。

- `get_1d_sincos_pos_embed_from_grid` 断言 `embed_dim % 2 == 0`。`src/onescience/modules/func_utils/stormer_utils.py:90`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.stormer-components`。

- `src/onescience/modules/attention/stormerattention.py`
- `src/onescience/modules/embedding/stormerembedding.py`
- `src/onescience/modules/embedding/stormertimestepembedder.py`
- `src/onescience/modules/func_utils/stormer_utils.py`
- `src/onescience/modules/head/stormerhead.py`
- `src/onescience/modules/mlp/stormermlp.py`
- `src/onescience/modules/transformer/stormerblock.py`

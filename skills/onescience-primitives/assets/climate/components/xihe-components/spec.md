# component_info

Xihe 特征组注意力、融合层、MLP 和分布式 Transformer。

实现入口包括 `DistributedFeatureGroupingAttention`, `DistributedFeatureUngroupingAttention`, `FeatureGroupingAttention`, `FeatureUngroupingAttention`, `change_mask`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

沿消费者核对特征组和窗口，分布式路线同步检查张量分片。

- `DistributedFeatureGroupingAttention.forward` 调用的对象成员包括 `norm`、`group_vectors.expand`、`attn`、`proj`、`proj_drop`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`
- `DistributedFeatureUngroupingAttention.forward` 调用的对象成员包括 `norm_x`、`norm_g`、`attn`、`attn_proj`、`proj_drop`、`concat_proj`。`src/onescience/modules/attention/xihedistributedfeatureungroupattention.py:55`
- `FeatureGroupingAttention.forward` 调用的对象成员包括 `norm`、`group_vectors.expand`、`attn`、`proj_drop`、`proj`。`src/onescience/modules/attention/xihefeaturegroupattention.py:69`
- `FeatureUngroupingAttention.forward` 调用的对象成员包括 `norm_x`、`norm_g`、`attn`、`proj_drop`、`attn_proj`、`concat_proj`。`src/onescience/modules/attention/xihefeatureungroupattention.py:66`
- `XiheDistributedGlobalSIEFuser.forward` 调用的对象成员包括 `feature_grouping`、`group_propagation`、`feature_ungrouping`。`src/onescience/modules/fuser/xihedistributedglobalsiefuser.py:40`
- `XiheDistributedMlp.forward` 调用的对象成员包括 `norm1`、`mlp_token`、`norm2`、`mlp_channel`。`src/onescience/modules/mlp/xihedistributedmlp.py:41`
- `XiheMlp.forward` 调用的对象成员包括 `norm1`、`mlp_token`、`norm2`、`mlp_channel`。`src/onescience/modules/mlp/xihemlp.py:68`

# input_schema

按组编码的气象变量特征和可选分布式上下文。

- `DistributedFeatureGroupingAttention.forward` `obj` 中直接读取 `x`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`
- `DistributedFeatureUngroupingAttention.forward` `obj` 中直接读取 `y`、`x`。`src/onescience/modules/attention/xihedistributedfeatureungroupattention.py:55`
- `FeatureGroupingAttention.forward` `obj` 中直接读取 `x`、`mask`。`src/onescience/modules/attention/xihefeaturegroupattention.py:69`
- `FeatureUngroupingAttention.forward` `obj` 中直接读取 `y`、`x`。`src/onescience/modules/attention/xihefeatureungroupattention.py:66`
- `change_mask` 的形参包括 `mask_full`、`x`、`h_out`、`w_out`。`src/onescience/modules/func_utils/xihe_utils.py:8`
- `XiheDistributedFuser.forward` `obj` 中直接读取 `x`。`src/onescience/modules/fuser/xihedistributedfuser.py:61`
- `XiheDistributedGlobalSIEFuser.forward` `obj` 中直接读取 `x`。`src/onescience/modules/fuser/xihedistributedglobalsiefuser.py:40`
- `XiheDistributedLocalSIEFuser.forward` `obj` 中直接读取 `x`。`src/onescience/modules/fuser/xihedistributedlocalsiefuser.py:43`
- `XiheDistributedMlp.forward` 的形参包括 `x`。`src/onescience/modules/mlp/xihedistributedmlp.py:41`

# output_schema

经组内或组间处理后的特征。

- `DistributedFeatureGroupingAttention.forward` 的源码返回分支包括 None、`G_prime`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`
- `DistributedFeatureUngroupingAttention.forward` 的源码返回分支包括 `x_out`。`src/onescience/modules/attention/xihedistributedfeatureungroupattention.py:55`
- `FeatureGroupingAttention.forward` 的源码返回分支包括 None、`G_prime`。`src/onescience/modules/attention/xihefeaturegroupattention.py:69`
- `FeatureUngroupingAttention.forward` 的源码返回分支包括 `x_out`。`src/onescience/modules/attention/xihefeatureungroupattention.py:66`
- `change_mask` 的源码返回分支包括 `mask_coarse`。`src/onescience/modules/func_utils/xihe_utils.py:8`
- `XiheDistributedFuser.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fuser/xihedistributedfuser.py:61`
- `XiheDistributedGlobalSIEFuser.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fuser/xihedistributedglobalsiefuser.py:40`
- `XiheDistributedLocalSIEFuser.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fuser/xihedistributedlocalsiefuser.py:43`
- `XiheDistributedMlp.forward` 的源码返回分支包括 `y`。`src/onescience/modules/mlp/xihedistributedmlp.py:41`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `DistributedFeatureGroupingAttention` 的构造或函数参数包括 `dim`、`num_heads=12`、`drop_layer=nn.Dropout`、`num_groups=32`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`、`LN=nn.LayerNorm`、`config=None`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:8`
- `DistributedFeatureUngroupingAttention` 的构造或函数参数包括 `dim`、`num_heads=12`、`drop_layer=nn.Dropout`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`、`LN=nn.LayerNorm`、`config=None`。`src/onescience/modules/attention/xihedistributedfeatureungroupattention.py:8`
- `FeatureGroupingAttention` 的构造或函数参数包括 `dim`、`num_heads=12`、`drop_layer=nn.Dropout`、`num_groups=32`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`、`LN=nn.LayerNorm`。`src/onescience/modules/attention/xihefeaturegroupattention.py:6`
- `FeatureUngroupingAttention` 的构造或函数参数包括 `dim`、`num_heads=12`、`drop_layer=nn.Dropout`、`qkv_bias=True`、`attn_drop=0.0`、`proj_drop=0.0`、`LN=nn.LayerNorm`。`src/onescience/modules/attention/xihefeatureungroupattention.py:4`
- `change_mask` 的构造或函数参数包括 `mask_full`、`x`、`h_out`、`w_out`。`src/onescience/modules/func_utils/xihe_utils.py:8`
- `XiheDistributedFuser` 的构造或函数参数包括 `dim`、`num_heads=None`、`num_heads_local=6`、`num_heads_global=12`、`window_size=(1, 6, 12)`、`depth_local=2`、`norm_layer=nn.LayerNorm`、`input_resolution`、`num_local`。`src/onescience/modules/fuser/xihedistributedfuser.py:10`
- `XiheDistributedGlobalSIEFuser` 的构造或函数参数包括 `dim`、`num_heads=12`、`norm_layer=nn.LayerNorm`、`qkv_bias=True`、`num_groups=32`、`config=None`。`src/onescience/modules/fuser/xihedistributedglobalsiefuser.py:9`
- `XiheDistributedLocalSIEFuser` 的构造或函数参数包括 `dim`、`depth=2`、`num_heads=6`、`window_size=(1, 6, 12)`、`qk_scale=None`、`norm_layer=nn.LayerNorm`、`input_resolution`、`mlp_ratio=4.0`、`qkv_bias=True`。`src/onescience/modules/fuser/xihedistributedlocalsiefuser.py:10`
- `XiheDistributedMlp` 的构造或函数参数包括 `dim`、`act_layer=nn.GELU`、`num_groups=32`、`mlp_ratio=4.0`、`drop=0.0`、`LN=nn.LayerNorm`、`config=None`。`src/onescience/modules/mlp/xihedistributedmlp.py:6`
- `XiheMlp` 的构造或函数参数包括 `dim`、`act_layer=nn.GELU`、`num_groups=32`、`mlp_ratio=4.0`、`drop=0.0`、`LN=nn.LayerNorm`。`src/onescience/modules/mlp/xihemlp.py:5`

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`。

OneScience 内部导入包括 `onescience.distributed.megatron`、`onescience.modules.attention`、`onescience.modules.func_utils`、`onescience.modules.mlp`、`onescience.modules.transformer`。

# usage_and_risks

核对特征组顺序及跨阶段的布局，分布式分支使用同一通信配置。

- `DistributedFeatureGroupingAttention.forward` 断言 `mask_tokens.shape == (B, N)`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`
- `FeatureGroupingAttention.forward` 断言 `mask_tokens.shape == (B, N)`。`src/onescience/modules/attention/xihefeaturegroupattention.py:69`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.xihe-components`。

- `src/onescience/modules/attention/xihedistributedfeaturegroupattention.py`
- `src/onescience/modules/attention/xihedistributedfeatureungroupattention.py`
- `src/onescience/modules/attention/xihefeaturegroupattention.py`
- `src/onescience/modules/attention/xihefeatureungroupattention.py`
- `src/onescience/modules/func_utils/xihe_utils.py`
- `src/onescience/modules/fuser/xihedistributedfuser.py`
- `src/onescience/modules/fuser/xihedistributedglobalsiefuser.py`
- `src/onescience/modules/fuser/xihedistributedlocalsiefuser.py`
- `src/onescience/modules/mlp/xihedistributedmlp.py`
- `src/onescience/modules/mlp/xihemlp.py`
- `src/onescience/modules/transformer/xihedistributedlocaltransformer.py`
- `src/onescience/modules/transformer/xihelocaltransformer.py`
- `src/onescience/modules/transformer/xihetransformer.py`

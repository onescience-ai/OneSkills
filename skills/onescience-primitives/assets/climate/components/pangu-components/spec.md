# component_info

Pangu 的混合变量维和气压层网格组件以及分布式融合。

实现入口包括 `DistributedMlp`, `Mlp`, `DropPath`, `PanguDistributedFuser`, `DropPath`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按模型的压力层与变量布局检查窗口和阶段交接。

- `DistributedMlp.forward` 调用的对象成员包括 `fc1`、`act`、`drop`、`fc2`。`src/onescience/modules/func_utils/pangu_utils.py:47`
- `Mlp.forward` 调用的对象成员包括 `fc1`、`act`、`drop`、`fc2`。`src/onescience/modules/func_utils/pangu_utils.py:73`
- `Mlp.forward` 调用的对象成员包括 `fc1`、`act`、`drop`、`fc2`。`src/onescience/modules/layer/pangu_layer.py:40`

# input_schema

地表和高空 token、压力层布局及阶段配置。

- `DistributedMlp.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:47`
- `Mlp.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:73`
- `DropPath.forward` 的形参包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:113`
- `PanguDistributedFuser.forward` 的形参包括 `x`。`src/onescience/modules/fuser/pangudistributedfuser.py:90`
- `DropPath.forward` 的形参包括 `x`。`src/onescience/modules/layer/pangu_layer.py:16`
- `Mlp.forward` 的形参包括 `x`。`src/onescience/modules/layer/pangu_layer.py:40`

# output_schema

窗口融合、采样或分布式气象中间表示。

- `DistributedMlp.forward` 的源码返回分支包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:47`
- `Mlp.forward` 的源码返回分支包括 `x`。`src/onescience/modules/func_utils/pangu_utils.py:73`
- `DropPath.forward` 的源码返回分支包括 `drop_path(x, self.drop_prob, self.training, self.scale_by_keep)`。`src/onescience/modules/func_utils/pangu_utils.py:113`
- `PanguDistributedFuser.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fuser/pangudistributedfuser.py:90`
- `DropPath.forward` 的源码返回分支包括 `drop_path(x, self.drop_prob, self.training, self.scale_by_keep)`。`src/onescience/modules/layer/pangu_layer.py:16`
- `Mlp.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/pangu_layer.py:40`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `DistributedMlp` 的构造或函数参数包括 `in_features`、`hidden_features=None`、`out_features=None`、`act_layer=nn.GELU`、`drop=0.0`、`config=None`。`src/onescience/modules/func_utils/pangu_utils.py:8`
- `Mlp` 的构造或函数参数包括 `in_features`、`hidden_features=None`、`out_features=None`、`act_layer=nn.GELU`、`drop=0.0`。`src/onescience/modules/func_utils/pangu_utils.py:56`
- `DropPath` 的构造或函数参数包括 `scale_by_keep=True`、`drop_prob=0.0`。`src/onescience/modules/func_utils/pangu_utils.py:103`
- `PanguDistributedFuser` 的构造或函数参数包括 `dim`、`depth`、`num_heads`、`window_size`、`qk_scale=None`、`norm_layer=nn.LayerNorm`、`input_resolution`、`mlp_ratio=4.0`、`qkv_bias=True`。`src/onescience/modules/fuser/pangudistributedfuser.py:8`
- `DropPath` 的构造或函数参数包括 `scale_by_keep=True`、`drop_prob=0.0`。`src/onescience/modules/layer/pangu_layer.py:6`
- `Mlp` 的构造或函数参数包括 `in_features`、`hidden_features=None`、`out_features=None`、`act_layer=nn.GELU`、`drop=0.0`。`src/onescience/modules/layer/pangu_layer.py:23`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.distributed.megatron`、`onescience.modules.transformer`。

# usage_and_risks

逐层核对 pressure level 组织、窗口和分区布局。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.pangu-components`。

- `src/onescience/modules/func_utils/pangu_utils.py`
- `src/onescience/modules/fuser/pangudistributedfuser.py`
- `src/onescience/modules/layer/pangu_layer.py`

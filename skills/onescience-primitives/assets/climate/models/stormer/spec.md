# architecture_overview

Stormer 把多变量天气场嵌入 token，以 lead time 条件化 Transformer 并还原到格点场。

`Stormer` 的成员中，`embedding` 对应 `StormerWeatherEmbedding`、`embed_norm_layer` 对应 `nn.LayerNorm`、`t_embedder` 对应 `StormerTimestepEmbedder`、`blocks` 对应 `nn.ModuleList`、`head` 对应 `StormerFinalLayer`。`src/onescience/models/stormer/stormer.py:44`

# parameter_scale

网格尺寸、patch、隐藏宽度和深度决定 token 和参数规模。

- `Stormer` 的构造或函数参数包括 `in_img_size`、`patch_size=2`、`hidden_size=1024`、`depth=24`、`num_heads=16`、`variables`、`mlp_ratio=4.0`。`src/onescience/models/stormer/stormer.py:44`

# architecture_structure

多变量 patch 嵌入和时效嵌入共同条件化 Transformer，最后恢复各变量格点。

- `Stormer` 的构造成员包括 `embedding`（`StormerWeatherEmbedding`）、`embed_norm_layer`（`nn.LayerNorm`）、`t_embedder`（`StormerTimestepEmbedder`）、`blocks`（`nn.ModuleList`）、`head`（`StormerFinalLayer`）。`src/onescience/models/stormer/stormer.py:44`

# input_schema

输入天气场 x、按通道排列的 variables 和时间间隔 time_interval。

- `Stormer.forward` 的形参包括 `x`、`variables`、`time_interval`、`use_checkpoint`。`src/onescience/models/stormer/stormer.py:168`

# output_schema

按原生变量顺序恢复的格点预测。

- `Stormer.forward` 的源码返回分支包括 `x`。`src/onescience/models/stormer/stormer.py:168`

# shape_transformations

天气场切成空间 patch 后进入 token 序列，输出投影根据 patch 布局恢复规则网格。

- `Stormer.forward` 中 `x` 取 `F.pad(x, (0, 0, self.pad_size, 0), 'constant', 0)`。`src/onescience/models/stormer/stormer.py:168`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.models.meta`、`onescience.modules.embedding`、`onescience.modules.func_utils`、`onescience.modules.head`、`onescience.modules.transformer`。

相关组件原语为 `climate.components.stormer-components`。

# common_modification_points

变更 patch 尺寸、变量集或时效条件时同步检查输入嵌入和格点恢复。

- `Stormer.forward` 调用的对象成员包括 `_do_embed`、`t_embedder`、`head`、`unpatchify`。`src/onescience/models/stormer/stormer.py:168`

# implementation_risks

校对变量列表、网格 patch 和时间单位。模型输出的含义取决于配套数据处理与目标定义。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.stormer`。

- `src/onescience/models/stormer/stormer.py`

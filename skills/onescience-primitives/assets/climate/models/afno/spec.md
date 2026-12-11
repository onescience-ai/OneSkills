# architecture_overview

把规则网格切成 patch，在频域按通道块做自适应混合，然后恢复格点。PrecipNet 将 AFNO 骨干的输出接入降水头。

`PrecipNet` 的成员中，`ppad` 对应 `PeriodicPad2d`、`conv` 对应 `nn.Conv2d`、`act` 对应 `nn.ReLU`。`src/onescience/models/afno/afnonet.py:152`

# parameter_scale

网格、patch 尺寸、隐藏宽度和频域分块共同决定 token 数与频域开销。

- `PrecipNet` 的构造或函数参数包括 `params`、`backbone`。`src/onescience/models/afno/afnonet.py:152`
- `AFNONet` 的构造或函数参数包括 `img_size=(720, 1440)`、`patch_size=(16, 16)`、`embed_dim=768`、`depth=12`、`params`、`in_chans=2`、`out_chans=2`、`mlp_ratio=4.0`、`drop_rate=0.0`。`src/onescience/models/afno/afnonet.py:171`

# architecture_structure

PatchEmbed 把空间网格转为 patch 特征。AFNO2D 在频域分块混合，主干再将 patch 展开成输出格点。

- `PrecipNet` 的构造成员包括 `ppad`（`PeriodicPad2d`）、`conv`（`nn.Conv2d`）、`act`（`nn.ReLU`）。`src/onescience/models/afno/afnonet.py:152`
- `AFNONet` 的构造成员包括 `patch_embed`（`PatchEmbed`）、`pos_embed`（`nn.Parameter`）、`pos_drop`（`nn.Dropout`）、`blocks`（`nn.ModuleList`）、`head`（`nn.Linear`）。`src/onescience/models/afno/afnonet.py:171`

# input_schema

符合构造网格、patch 尺寸和输入通道的二维场。

- `PrecipNet.forward` 的形参包括 `x`。`src/onescience/models/afno/afnonet.py:164`
- `AFNONet.forward` 的形参包括 `x`。`src/onescience/models/afno/afnonet.py:244`

# output_schema

AFNONet 恢复二维输出场，PrecipNet 输出降水分支结果。

- `PrecipNet.forward` 的源码返回分支包括 `x`。`src/onescience/models/afno/afnonet.py:164`
- `AFNONet.forward` 的源码返回分支包括 `x`。`src/onescience/models/afno/afnonet.py:244`

# shape_transformations

张量从二维规则场变为 patch 网格，输出端按 patch 的两个空间轴恢复。

# key_dependencies

相关源码可见外部导入 `einops`、`numpy`、`timm`、`torch`。

OneScience 内部导入包括 `onescience.utils.fcn`。

# common_modification_points

更改网格优先同步构造尺寸、patch 除数和位置表。更改输出变量时重配恢复头。

- `PrecipNet.forward` 调用的对象成员包括 `backbone`、`ppad`、`conv`、`act`。`src/onescience/models/afno/afnonet.py:164`
- `AFNONet.forward` 调用的对象成员包括 `forward_features`、`head`。`src/onescience/models/afno/afnonet.py:244`

# implementation_risks

初始化时固定网格尺寸、patch 大小和输入输出通道。FourCastNet 的模型卡单独规定天气变量和预处理。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.afno`。

- `src/onescience/models/afno/afnonet.py`

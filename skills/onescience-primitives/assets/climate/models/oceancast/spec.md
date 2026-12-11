# architecture_overview

OceanCast 在 patch 网格上进行特征建模，再把预测重排为 (B,C_out,H,W) 海洋场。

`OceanCast` 的成员中，`pos_embed` 对应 `nn.Parameter`、`pos_drop` 对应 `nn.Dropout`、`patch_embed` 对应 `OneEmbedding`、`blocks` 对应 `nn.ModuleList`、`head` 对应 `nn.Linear`。`src/onescience/models/oceancast/oceancast.py:13`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `OceanCast` 的构造或函数参数包括 `img_size=(160, 360)`、`patch_size=(4, 4)`、`embed_dim=768`、`depth=12`、`in_chans=72`、`out_chans=24`、`mlp_ratio=4.0`、`drop_rate=0.0`、`drop_path_rate=0.0`。`src/onescience/models/oceancast/oceancast.py:13`

# architecture_structure

海洋网格经 patch 嵌入、位置编码及主干块处理，预测头将 patch 还原为格点。

- `OceanCast` 的构造成员包括 `pos_embed`（`nn.Parameter`）、`pos_drop`（`nn.Dropout`）、`patch_embed`（`OneEmbedding`）、`blocks`（`nn.ModuleList`）、`head`（`nn.Linear`）。`src/onescience/models/oceancast/oceancast.py:13`

# input_schema

按模型 img_size、patch_size 与变量通道组织的二维海洋场。

- `OceanCast.forward` 的形参包括 `x`。`src/onescience/models/oceancast/oceancast.py:74`

# output_schema

恢复为 (B,C_out,H,W) 的海洋场。

- `OceanCast.forward` 的源码返回分支包括 `x`。`src/onescience/models/oceancast/oceancast.py:74`

# shape_transformations

主干内部使用 (B,H_patch,W_patch,D)，恢复时重排成 (B,C_out,H,W)。

- `OceanCast.forward` 中 `x` 取 `x.reshape(B, self.h, self.w, self.embed_dim)`。`src/onescience/models/oceancast/oceancast.py:74`

# key_dependencies

相关源码可见外部导入 `einops`、`numpy`、`timm`、`torch`。

OneScience 内部导入包括 `onescience.modules.afno`、`onescience.modules.embedding`、`onescience.modules.fc`、`onescience.modules.fuser`。

# common_modification_points

改变网格尺寸涉及位置表示、网格 patch 和恢复头。变更变量或深度层时保持输入输出通道配套。

- `OceanCast.forward` 调用的对象成员包括 `patch_embed`、`pos_drop`、`head`。`src/onescience/models/oceancast/oceancast.py:74`

# implementation_risks

经纬网格、变量、深度层与海陆掩膜必须和训练数据一致。误差统计只在有物理意义的有效区域计算。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.oceancast`。

- `src/onescience/models/oceancast/oceancast.py`

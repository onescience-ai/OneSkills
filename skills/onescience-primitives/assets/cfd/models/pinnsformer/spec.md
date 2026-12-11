# architecture_overview

提供时空坐标版 PINNsformer 和 PINNs、FLS、QRes 基线，包含一维及二维变体。

`PINNsformer1D` 的成员中，`linear_emb` 对应 `nn.Linear`、`encoder` 对应 `Encoder`、`decoder` 对应 `Decoder`、`linear_out` 对应 `nn.Sequential`。`src/onescience/models/pinnsformer/pinnsformer.py:97`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `PINNsformer1D` 的构造或函数参数包括 `d_model`、`heads`、`d_out`、`d_hidden`、`N`。`src/onescience/models/pinnsformer/pinnsformer.py:97`
- `PINNsformer2D` 的构造或函数参数包括 `d_model`、`heads`、`d_out`、`d_hidden`、`N`。`src/onescience/models/pinnsformer/pinnsformer.py:125`
- `PINNs1D` 的构造或函数参数包括 `in_dim`、`hidden_dim`、`out_dim`、`num_layer`。`src/onescience/models/pinnsformer/pinn.py:9`
- `PINNs2D` 的构造或函数参数包括 `in_dim`、`hidden_dim`、`out_dim`、`num_layer`。`src/onescience/models/pinnsformer/pinn.py:32`
- `FLS1D` 的构造或函数参数包括 `in_dim`、`hidden_dim`、`out_dim`、`num_layer`。`src/onescience/models/pinnsformer/fls.py:18`

# architecture_structure

时空坐标序列进入 PINNsformer 的注意力编码与解码。对照方法使用 PINNs、FLS 或 QRes。

- `PINNsformer1D` 的构造成员包括 `linear_emb`（`nn.Linear`）、`encoder`（`Encoder`）、`decoder`（`Decoder`）、`linear_out`（`nn.Sequential`）。`src/onescience/models/pinnsformer/pinnsformer.py:97`
- `PINNsformer2D` 的构造成员包括 `linear_emb`（`nn.Linear`）、`encoder`（`Encoder`）、`decoder`（`Decoder`）、`linear_out`（`nn.Sequential`）。`src/onescience/models/pinnsformer/pinnsformer.py:125`
- `PINNs1D` 的构造成员包括 `linear`（`nn.Sequential`）。`src/onescience/models/pinnsformer/pinn.py:9`
- `PINNs2D` 的构造成员包括 `linear`（`nn.Sequential`）。`src/onescience/models/pinnsformer/pinn.py:32`
- `FLS1D` 的构造成员包括 `linear`（`nn.Sequential`）。`src/onescience/models/pinnsformer/fls.py:18`

# input_schema

按一维或二维实现组织的时空坐标，模型学习点值或时间片段上的物理场。

- `PINNsformer1D.forward` 的形参包括 `x`、`t`。`src/onescience/models/pinnsformer/pinnsformer.py:113`
- `PINNsformer2D.forward` 的形参包括 `x`、`y`、`t`。`src/onescience/models/pinnsformer/pinnsformer.py:141`
- `PINNs1D.forward` 的形参包括 `x`、`t`。`src/onescience/models/pinnsformer/pinn.py:26`
- `PINNs2D.forward` 的形参包括 `x`、`y`、`t`。`src/onescience/models/pinnsformer/pinn.py:49`
- `FLS1D.forward` 的形参包括 `x`、`t`。`src/onescience/models/pinnsformer/fls.py:35`
- `FLS2D.forward` 的形参包括 `x`、`y`、`t`。`src/onescience/models/pinnsformer/fls.py:57`
- `QRes1D.forward` 的形参包括 `x`、`t`。`src/onescience/models/pinnsformer/qres.py:34`
- `QRes2D.forward` 的形参包括 `x`、`y`、`t`。`src/onescience/models/pinnsformer/qres.py:50`

# output_schema

预测物理场，边界和 PDE 残差由外部训练步骤计算。

- `PINNsformer1D.forward` 的源码返回分支包括 `output`。`src/onescience/models/pinnsformer/pinnsformer.py:113`
- `PINNsformer2D.forward` 的源码返回分支包括 `output`。`src/onescience/models/pinnsformer/pinnsformer.py:141`
- `PINNs1D.forward` 的源码返回分支包括 `self.linear(src)`。`src/onescience/models/pinnsformer/pinn.py:26`
- `PINNs2D.forward` 的源码返回分支包括 `self.linear(src)`。`src/onescience/models/pinnsformer/pinn.py:49`
- `FLS1D.forward` 的源码返回分支包括 `self.linear(src)`。`src/onescience/models/pinnsformer/fls.py:35`
- `FLS2D.forward` 的源码返回分支包括 `self.linear(src)`。`src/onescience/models/pinnsformer/fls.py:57`
- `QRes1D.forward` 的源码返回分支包括 `src`。`src/onescience/models/pinnsformer/qres.py:34`
- `QRes2D.forward` 的源码返回分支包括 `src`。`src/onescience/models/pinnsformer/qres.py:50`

# shape_transformations

一维和二维实现分别组织坐标。计算 PDE 残差的训练端需要保留坐标梯度。

- `PINNsformer1D.forward` 中 `src` 取 `torch.cat((x, t), dim=-1)`。`src/onescience/models/pinnsformer/pinnsformer.py:113`
- `PINNsformer2D.forward` 中 `src` 取 `torch.cat((x, y, t), dim=-1)`。`src/onescience/models/pinnsformer/pinnsformer.py:141`
- `PINNs1D.forward` 中 `src` 取 `torch.cat((x, t), dim=-1)`。`src/onescience/models/pinnsformer/pinn.py:26`
- `PINNs2D.forward` 中 `src` 取 `torch.cat((x, y, t), dim=-1)`。`src/onescience/models/pinnsformer/pinn.py:49`
- `FLS1D.forward` 中 `src` 取 `torch.cat((x, t), dim=-1)`。`src/onescience/models/pinnsformer/fls.py:35`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.utils.pinnsformer_util`。

# common_modification_points

更换时空坐标组织或 PDE 时复核自动微分轴、初边界样本和时间片设置。

- `PINNsformer1D.forward` 调用的对象成员包括 `linear_emb`、`encoder`、`decoder`、`linear_out`。`src/onescience/models/pinnsformer/pinnsformer.py:113`
- `PINNsformer2D.forward` 调用的对象成员包括 `linear_emb`、`encoder`、`decoder`、`linear_out`。`src/onescience/models/pinnsformer/pinnsformer.py:141`
- `PINNs1D.forward` 调用的对象成员包括 `linear`。`src/onescience/models/pinnsformer/pinn.py:26`

# implementation_risks

训练流程负责构造时间序列、配点、初边界条件及 PDE 残差。残差计算需要保留相应坐标的梯度。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.pinnsformer`。

- `src/onescience/models/pinnsformer/pinnsformer.py`
- `src/onescience/models/pinnsformer/pinn.py`
- `src/onescience/models/pinnsformer/fls.py`
- `src/onescience/models/pinnsformer/qres.py`

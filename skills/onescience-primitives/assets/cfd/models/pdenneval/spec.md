# architecture_overview

PDENNEval 提供按 PDE 维度组织的 DeepONet、FNO、PINO 骨干、MPNN、U-Net 与 UNO 实现。

`DeepONet` 的成员中，`activation_trunk` 对应 `_get_act`、`branch` 对应 `MLP`、`trunk` 对应 `MLP`。`src/onescience/models/pdenneval/deeponet.py:62`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `DeepONet` 的构造或函数参数包括 `layer_sizes_branch`、`layer_sizes_trunk`、`activation`、`kernel_initializer`。`src/onescience/models/pdenneval/deeponet.py:62`
- `FNO1d` 的构造或函数参数包括 `num_channels`、`modes=16`、`width=64`、`initial_step=10`。`src/onescience/models/pdenneval/fno.py:40`
- `FNO2d` 的构造或函数参数包括 `num_channels`、`modes1=12`、`modes2=12`、`width=20`、`initial_step=10`。`src/onescience/models/pdenneval/fno.py:147`
- `FNO3d` 的构造或函数参数包括 `num_channels`、`modes1=8`、`modes2=8`、`modes3=8`、`width=20`、`initial_step=10`。`src/onescience/models/pdenneval/fno.py:265`
- `FNO2d` 的构造或函数参数包括 `modes1`、`modes2`、`width=64`、`fc_dim=128`、`layers=None`、`in_dim=3`、`out_dim=1`、`act='gelu'`、`pad_ratio=[0.0, 0.1]`。`src/onescience/models/pdenneval/pino_fno.py:247`

# architecture_structure

基准集合包含坐标查询、Fourier、图消息传递和多尺度卷积实现。

- `DeepONet` 的构造成员包括 `activation_trunk`（`_get_act`）、`branch`（`MLP`）、`trunk`（`MLP`）。`src/onescience/models/pdenneval/deeponet.py:62`
- `FNO1d` 的构造成员包括 `fc0`（`nn.Linear`）、`conv0`（`SpectralConv1d`）、`conv1`（`SpectralConv1d`）、`conv2`（`SpectralConv1d`）、`conv3`（`SpectralConv1d`）、`w0`（`nn.Conv1d`）、`w1`（`nn.Conv1d`）。`src/onescience/models/pdenneval/fno.py:40`
- `FNO2d` 的构造成员包括 `fc0`（`nn.Linear`）、`conv0`（`SpectralConv2d_fast`）、`conv1`（`SpectralConv2d_fast`）、`conv2`（`SpectralConv2d_fast`）、`conv3`（`SpectralConv2d_fast`）、`w0`（`nn.Conv2d`）、`w1`（`nn.Conv2d`）。`src/onescience/models/pdenneval/fno.py:147`
- `FNO3d` 的构造成员包括 `fc0`（`nn.Linear`）、`conv0`（`SpectralConv3d`）、`conv1`（`SpectralConv3d`）、`conv2`（`SpectralConv3d`）、`conv3`（`SpectralConv3d`）、`w0`（`nn.Conv3d`）、`w1`（`nn.Conv3d`）。`src/onescience/models/pdenneval/fno.py:265`
- `FNO2d` 的构造成员包括 `fc0`（`nn.Linear`）、`sp_convs`（`nn.ModuleList`）、`ws`（`nn.ModuleList`）、`fc1`（`nn.Linear`）、`fc2`（`nn.Linear`）、`fc3`（`nn.Linear`）、`act`（`_get_act`）。`src/onescience/models/pdenneval/pino_fno.py:247`

# input_schema

各 PDE 实现要求的函数采样、查询坐标、规则网格张量或图。

- `DeepONet.forward` 的形参包括 `inputs`。`src/onescience/models/pdenneval/deeponet.py:100`
- `FNO1d.forward` 的形参包括 `x`、`grid`。`src/onescience/models/pdenneval/fno.py:74`
- `FNO2d.forward` 的形参包括 `x`、`grid`。`src/onescience/models/pdenneval/fno.py:183`
- `FNO3d.forward` 的形参包括 `x`、`grid`。`src/onescience/models/pdenneval/fno.py:306`
- `FNO2d.forward` 的形参包括 `x`。`src/onescience/models/pdenneval/pino_fno.py:295`
- `MPNN.forward` 的形参包括 `data`、`v`。`src/onescience/models/pdenneval/mpnn.py:155`
- `UNet2d.forward` 的形参包括 `x`。`src/onescience/models/pdenneval/unet.py:118`
- `UNO2d.forward` 的形参包括 `x`、`grid`。`src/onescience/models/pdenneval/uno.py:103`

# output_schema

按具体算子返回场预测，PINO 的 PDE 残差由训练端评估。

- `DeepONet.forward` 的源码返回分支包括 `x`。`src/onescience/models/pdenneval/deeponet.py:100`
- `FNO1d.forward` 的源码返回分支包括 `x.unsqueeze(-2)`。`src/onescience/models/pdenneval/fno.py:74`
- `FNO2d.forward` 的源码返回分支包括 `x.unsqueeze(-2)`。`src/onescience/models/pdenneval/fno.py:183`
- `FNO3d.forward` 的源码返回分支包括 `x.unsqueeze(-2)`。`src/onescience/models/pdenneval/fno.py:306`
- `FNO2d.forward` 的源码返回分支包括 `x`。`src/onescience/models/pdenneval/pino_fno.py:295`
- `MPNN.forward` 的源码返回分支包括 `out`。`src/onescience/models/pdenneval/mpnn.py:155`
- `UNet2d.forward` 的源码返回分支包括 `self.conv(dec1)`。`src/onescience/models/pdenneval/unet.py:118`
- `UNO2d.forward` 的源码返回分支包括 `x_out.unsqueeze(-2)`。`src/onescience/models/pdenneval/uno.py:103`

# shape_transformations

规则网格、坐标查询和图输入分别保留各自返回布局。

- `DeepONet.forward` 中 `x` 取 `torch.unsqueeze(x, 1)`。`src/onescience/models/pdenneval/deeponet.py:100`
- `FNO1d.forward` 中 `x` 取 `torch.cat((x, grid), dim=-1)`，`x` 取 `x.permute(0, 2, 1)`，`x` 取 `F.pad(x, [0, self.padding])`，返回 `x.unsqueeze(-2)`。`src/onescience/models/pdenneval/fno.py:74`
- `FNO2d.forward` 中 `x` 取 `torch.cat((x, grid), dim=-1)`，`x` 取 `x.permute(0, 3, 1, 2)`，`x` 取 `F.pad(x, [0, self.padding, 0, self.padding])`，`x` 取 `x.permute(0, 2, 3, 1)`，返回 `x.unsqueeze(-2)`。`src/onescience/models/pdenneval/fno.py:183`
- `FNO3d.forward` 中 `x` 取 `torch.cat((x, grid), dim=-1)`，`x` 取 `x.permute(0, 4, 1, 2, 3)`，`x` 取 `F.pad(x, [0, self.padding])`，`x` 取 `x.permute(0, 2, 3, 4, 1)`，返回 `x.unsqueeze(-2)`。`src/onescience/models/pdenneval/fno.py:306`
- `FNO2d.forward` 中 `x` 取 `x.permute(0, 3, 1, 2)`，`x2` 取 `w(x.view(batchsize, self.layers[i], -1)).view(batchsize, self.layers[i + 1], size_x, size_y)`，`x` 取 `x.permute(0, 2, 3, 1)`。`src/onescience/models/pdenneval/pino_fno.py:295`

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`、`torch_geometric`。

OneScience 内部导入包括 `onescience.utils.pdenneval`。

# common_modification_points

更改问题维度、坐标采样或边界条件时，先检查各算子变体的输入布局和损失实现。

- `DeepONet.forward` 调用的对象成员包括 `branch`、`activation_trunk`、`trunk`。`src/onescience/models/pdenneval/deeponet.py:100`
- `FNO1d.forward` 调用的对象成员包括 `fc0`、`conv0`、`w0`、`conv1`、`w1`、`conv2`、`w2`、`conv3`、`w3`。`src/onescience/models/pdenneval/fno.py:74`
- `FNO2d.forward` 调用的对象成员包括 `fc0`、`conv0`、`w0`、`conv1`、`w1`、`conv2`、`w2`、`conv3`、`w3`。`src/onescience/models/pdenneval/fno.py:183`

# implementation_risks

共享数据划分、网格与误差定义后再比较。PINO 物理残差来自训练流程及方程配置。

- `DeepONet.forward` 条件 `x_func.shape[-1] != x_loc.shape[-1]` 成立时抛出 `AssertionError`。`src/onescience/models/pdenneval/deeponet.py:100`
- `FNO2d` 构造阶段断言 `len(pad_ratio) == 2`。`src/onescience/models/pdenneval/pino_fno.py:247`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.pdenneval`。

- `src/onescience/models/pdenneval/deeponet.py`
- `src/onescience/models/pdenneval/fno.py`
- `src/onescience/models/pdenneval/pino_fno.py`
- `src/onescience/models/pdenneval/mpnn.py`
- `src/onescience/models/pdenneval/unet.py`
- `src/onescience/models/pdenneval/uno.py`

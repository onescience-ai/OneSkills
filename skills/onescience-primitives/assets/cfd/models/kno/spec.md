# architecture_overview

KNO 在潜空间进行 Koopman 谱推进，含一维、二维和 Navier–Stokes 变体。

`KNO1D` 的成员中，`koopman_layer` 对应 `KoopmanOperator1D`、`w0` 对应 `nn.Conv1d`、`norm_layer` 对应 `nn.BatchNorm1d`。`src/onescience/models/kno/kno.py:20`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `KNO1D` 的构造或函数参数包括 `op_size`、`modes_x=16`、`normalization=False`、`encoder`、`decoder`、`decompose=4`、`linear_type=True`。`src/onescience/models/kno/kno.py:20`
- `KNO2D` 的构造或函数参数包括 `op_size`、`modes_x=12`、`modes_y=12`、`normalization=False`、`encoder`、`decoder`、`decompose=6`、`linear_type=True`。`src/onescience/models/kno/kno.py:62`
- `KNO2DNavierStokes` 的构造或函数参数包括 `input_channels`、`output_channels`、`op_size=32`、`modes_x=12`、`modes_y=12`、`normalization=False`、`spatial_shape`、`decompose=6`、`linear_type=True`。`src/onescience/models/kno/kno.py:109`

# architecture_structure

编码网格场后，在潜空间通过 Koopman 谱算子计算演化，再恢复预测和重建。

- `KNO1D` 的构造成员包括 `koopman_layer`（`KoopmanOperator1D`）、`w0`（`nn.Conv1d`）、`norm_layer`（`nn.BatchNorm1d`）。`src/onescience/models/kno/kno.py:20`
- `KNO2D` 的构造成员包括 `koopman_layer`（`KoopmanOperator2D`）、`w0`（`nn.Conv2d`）、`norm_layer`（`nn.BatchNorm2d`）。`src/onescience/models/kno/kno.py:62`
- `KNO2DNavierStokes` 的构造成员包括 `kno`（`KNO2D`）。`src/onescience/models/kno/kno.py:109`

# input_schema

规则栅格历史，Navier–Stokes 入口接收 pos 与 fx 并组织点特征。

- `KNO1D.forward` 的形参包括 `x`。`src/onescience/models/kno/kno.py:47`
- `KNO2D.forward` 的形参包括 `x`。`src/onescience/models/kno/kno.py:94`
- `KNO2DNavierStokes.forward` 的形参包括 `pos`、`fx`。`src/onescience/models/kno/kno.py:150`

# output_schema

KNO1D 和 KNO2D 返回预测与重建二元组。KNO2DNavierStokes 返回点级预测。

- `KNO1D.forward` 的源码返回分支包括 元组 `(self.dec(latent), x_reconstruct)`。`src/onescience/models/kno/kno.py:47`
- `KNO2D.forward` 的源码返回分支包括 元组 `(self.dec(latent), x_reconstruct)`。`src/onescience/models/kno/kno.py:94`
- `KNO2DNavierStokes.forward` 的源码返回分支包括 `prediction.reshape(batch_size, point_count, self.output_channels)`。`src/onescience/models/kno/kno.py:150`

# shape_transformations

1D 与 2D 使用各自频域维数。Navier–Stokes 入口将结果恢复为批次、点和通道。

- `KNO1D.forward` 中 `latent` 取 `encoded.permute(0, 2, 1)`，`latent` 取 `torch.tanh(shortcut + latent).permute(0, 2, 1)`。`src/onescience/models/kno/kno.py:47`
- `KNO2D.forward` 中 `latent` 取 `encoded.permute(0, 3, 1, 2)`，`latent` 取 `torch.tanh(shortcut + latent).permute(0, 2, 3, 1)`。`src/onescience/models/kno/kno.py:94`
- `KNO2DNavierStokes.forward` 中 `field` 取 `fx.reshape(batch_size, height, width, channels)`，返回 `prediction.reshape(batch_size, point_count, self.output_channels)`。`src/onescience/models/kno/kno.py:150`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.koopman`。

相关组件原语为 `cfd.components.koopman-components`。

# common_modification_points

改模态数先核对网格尺寸与空间轴。改历史长度后同步调整输入通道和预测几何。

- `KNO1D.forward` 调用的对象成员包括 `enc`、`dec`、`koopman_layer`、`w0`、`norm_layer`。`src/onescience/models/kno/kno.py:47`
- `KNO2D.forward` 调用的对象成员包括 `enc`、`dec`、`koopman_layer`、`w0`、`norm_layer`。`src/onescience/models/kno/kno.py:94`
- `KNO2DNavierStokes.forward` 调用的对象成员包括 `kno`。`src/onescience/models/kno/kno.py:150`

# implementation_risks

按变体保留输入网格布局和历史长度。多步评估时核对重建误差与预测误差。

- `KNO1D` 构造阶段条件 `self.decompose < 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:20`
- `KNO2D` 构造阶段条件 `self.decompose < 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:62`
- `KNO2DNavierStokes` 构造阶段条件 `int(output_channels) != 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:109`
- `KNO2DNavierStokes` 构造阶段条件 `len(self.spatial_shape) != 2 or min(self.spatial_shape) < 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:109`
- `KNO2DNavierStokes` 构造阶段条件 `self.input_channels < 1` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:109`
- `KNO2DNavierStokes.forward` 条件 `pos.shape != (batch_size, point_count, 2)` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:150`
- `KNO2DNavierStokes.forward` 条件 `point_count != height * width` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:150`
- `KNO2DNavierStokes.forward` 条件 `channels != self.input_channels` 成立时抛出 `ValueError`。`src/onescience/models/kno/kno.py:150`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.kno`。

- `src/onescience/models/kno/kno.py`

# architecture_overview

NequixTorch 在 PyTorch 中实现等变原子图卷积，提供模型加载入口和图级输出。

`NequixTorchConvolution` 的成员中，`linear_1` 对应 `o3.Linear`、`tp_conv` 对应 `TensorProductConv`、`tp` 对应 `o3.TensorProduct`、`sort` 对应 `Sort`、`radial_mlp` 对应 `MLP`。`src/onescience/models/nequix/model.py:346`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `NequixTorchConvolution` 的构造或函数参数包括 `input_irreps`、`output_irreps`、`sh_irreps`、`radial_basis_size`、`radial_mlp_size`、`radial_mlp_layers`、`mlp_init_scale`、`layer_norm=False`、`kernel=False`。`src/onescience/models/nequix/model.py:346`
- `NequixTorch` 的构造或函数参数包括 `cutoff=5.0`、`hidden_irreps='128x0e + 128x1o + 128x2e + 128x3o'`、`n_layers=5`、`radial_basis_size=8`、`radial_mlp_size=64`、`radial_mlp_layers=3`、`mlp_init_scale=4.0`、`scale=1.0`、`layer_norm=False`。`src/onescience/models/nequix/model.py:490`
- `load_model` 的构造或函数参数包括 `use_kernel=False`、`path`。`src/onescience/models/nequix/load.py:45`

# architecture_structure

NequixTorch 以等变卷积更新邻域特征，通过模型读出形成图级预测。

- `NequixTorchConvolution` 的构造成员包括 `linear_1`（`o3.Linear`）、`tp_conv`（`TensorProductConv`）、`tp`（`o3.TensorProduct`）、`sort`（`Sort`）、`radial_mlp`（`MLP`）、`linear_2`（`o3.Linear`）、`skip`（`o3.Linear`）。`src/onescience/models/nequix/model.py:346`
- `NequixTorch` 的构造成员包括 `readout`（`o3.Linear`）。`src/onescience/models/nequix/model.py:490`

# input_schema

与 NequixTorch 及其图构建匹配的原子结构。

- `NequixTorchConvolution.forward` 的形参包括 `features`、`species`、`sh`、`radial_basis`、`senders`、`receivers`。`src/onescience/models/nequix/model.py:458`
- `NequixTorch.forward` 的形参包括 `species`、`positions`、`edge_attr`、`edge_index`、`cell`、`n_node`、`n_edge`、`n_graph`。`src/onescience/models/nequix/model.py:601`
- `load_model` 的形参包括 `path`、`use_kernel`。`src/onescience/models/nequix/load.py:45`

# output_schema

由模型图级前向计算返回的预测属性。

- `NequixTorchConvolution.forward` 的源码返回分支包括 `self.gate(features)`。`src/onescience/models/nequix/model.py:458`
- `NequixTorch.forward` 的源码返回分支包括 元组 `(node_energies[:, 0], -minus_forces, stress)`。`src/onescience/models/nequix/model.py:601`
- `load_model` 的源码返回分支包括 元组 `(model, config)`。`src/onescience/models/nequix/load.py:45`

# shape_transformations

根据图的原子和边索引处理分阶通道。图与原子输出分别按批次和节点对齐。

# key_dependencies

相关源码可见外部导入 `e3nn`、`numpy`、`scipy`、`torch`。

# common_modification_points

更改邻接或读取头前确定模型输出约定。更换 e3nn 版本时在固定结构上做数值对比。

- `NequixTorchConvolution.forward` 调用的对象成员包括 `linear_1`、`radial_mlp`、`sort`、`tp_conv`、`tp`、`skip`、`linear_2`、`layer_norm`、`gate`。`src/onescience/models/nequix/model.py:458`
- `NequixTorch.forward` 调用的对象成员包括 `node_energies`。`src/onescience/models/nequix/model.py:601`

# implementation_risks

匹配 e3nn 后端、原子图字段和训练权重。检查周期位移和力的张量形状。

- `NequixTorchConvolution` 构造阶段断言 `not index_weights`。`src/onescience/models/nequix/model.py:346`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.nequix`。

- `src/onescience/models/nequix/model.py`
- `src/onescience/models/nequix/load.py`

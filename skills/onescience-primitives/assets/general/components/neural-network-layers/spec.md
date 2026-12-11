# component_info

通用层包括线性、卷积、采样、变换与激活。

实现入口包括 `Identity`, `Stan`, `SquarePlus`, `DoubleConv`, `Down`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按实际依赖选择实现，先校验通道和空间轴，再验证缩放或插值误差。

- `DoubleConv.forward` 调用的对象成员包括 `single_conv`、`double_conv`。`src/onescience/modules/layer/evolution/module.py:26`
- `Down.forward` 调用的对象成员包括 `maxpool_conv`。`src/onescience/modules/layer/evolution/module.py:41`
- `Up.forward` 调用的对象成员包括 `up`、`conv`。`src/onescience/modules/layer/evolution/module.py:56`
- `FourBodyInteraction.forward` 调用的对象成员包括 `message`。`src/onescience/modules/layer/four_body_interaction.py:89`
- `GenBlock.forward` 调用的对象成员包括 `shortcut`、`conv_0`、`pad`、`actvn`、`norm_0`、`conv_1`、`norm_1`。`src/onescience/modules/layer/generation/module.py:38`
- `SPADE.forward` 调用的对象成员包括 `param_free_norm`、`mlp_shared`、`mlp_gamma`、`pad`、`mlp_beta`。`src/onescience/modules/layer/generation/module.py:78`
- `GNNLayer.forward` 调用的对象成员包括 `edge_norm`、`f_edge`、`node_norm`、`f_node`。`src/onescience/modules/layer/gnn_layer.py:40`

# input_schema

各卷积、谱、归一化、插值或激活实现定义的特征张量。

- `Identity.forward` 的形参包括 `x`。`src/onescience/modules/layer/activations.py:16`
- `Stan.forward` 的形参包括 `x`。`src/onescience/modules/layer/activations.py:40`
- `SquarePlus.forward` 的形参包括 `x`。`src/onescience/modules/layer/activations.py:61`
- `DoubleConv.forward` 的形参包括 `x`。`src/onescience/modules/layer/evolution/module.py:26`
- `Down.forward` 的形参包括 `x`。`src/onescience/modules/layer/evolution/module.py:41`
- `Up.forward` 的形参包括 `x1`、`x2`。`src/onescience/modules/layer/evolution/module.py:56`
- `FourBodyInteraction.forward` 的形参包括 `edge_features`、`edge_vectors`、`quadruplets`。`src/onescience/modules/layer/four_body_interaction.py:89`
- `build_quadruplet_indices` 的形参包括 `edge_index`、`cell_shifts`、`num_nodes`。`src/onescience/modules/layer/four_body_interaction.py:7`
- `GenBlock.forward` 的形参包括 `x`、`evo`。`src/onescience/modules/layer/generation/module.py:38`

# output_schema

层级变换后的特征、频谱或插值结果。

- `Identity.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/activations.py:16`
- `Stan.forward` 的源码返回分支包括 `torch.tanh(x) * (1.0 + self.beta * x)`。`src/onescience/modules/layer/activations.py:40`
- `SquarePlus.forward` 的源码返回分支包括 `0.5 * (x + torch.sqrt(x * x + self.b))`。`src/onescience/modules/layer/activations.py:61`
- `DoubleConv.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/evolution/module.py:26`
- `Down.forward` 的源码返回分支包括 `x`。`src/onescience/modules/layer/evolution/module.py:41`
- `Up.forward` 的源码返回分支包括 `self.conv(x)`。`src/onescience/modules/layer/evolution/module.py:56`
- `FourBodyInteraction.forward` 的源码返回分支包括 `torch.zeros_like(edge_features).index_add_(0, middle, messages)`。`src/onescience/modules/layer/four_body_interaction.py:89`
- `build_quadruplet_indices` 的源码返回分支包括 `edge_index.new_empty((3, 0))`、`torch.stack((first[distinct], middle[distinct], last[distinct]))`。`src/onescience/modules/layer/four_body_interaction.py:7`
- `GenBlock.forward` 的源码返回分支包括 `out`。`src/onescience/modules/layer/generation/module.py:38`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `Stan` 的构造或函数参数包括 `out_features=1`。`src/onescience/modules/layer/activations.py:20`
- `DoubleConv` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel=3`、`mid_channels=None`。`src/onescience/modules/layer/evolution/module.py:6`
- `Down` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel=3`。`src/onescience/modules/layer/evolution/module.py:32`
- `Up` 的构造或函数参数包括 `in_channels`、`out_channels`、`kernel=3`、`bilinear=True`。`src/onescience/modules/layer/evolution/module.py:45`
- `FourBodyInteraction` 的构造或函数参数包括 `channels`、`hidden_channels=None`。`src/onescience/modules/layer/four_body_interaction.py:68`
- `build_quadruplet_indices` 的构造或函数参数包括 `edge_index`、`cell_shifts=None`、`num_nodes=None`。`src/onescience/modules/layer/four_body_interaction.py:7`
- `GenBlock` 的构造或函数参数包括 `fin`、`fout`、`opt`、`use_se=False`、`dilation=1`、`double_conv=False`。`src/onescience/modules/layer/generation/module.py:11`
- `SPADE` 的构造或函数参数包括 `norm_nc`、`label_nc`。`src/onescience/modules/layer/generation/module.py:59`
- `GNNLayer` 的构造或函数参数包括 `node_size=128`、`edge_size=128`、`output_size=None`、`layer_norm=False`、`n_hidden=2`。`src/onescience/modules/layer/gnn_layer.py:6`
- `MLP` 的构造或函数参数包括 `n_layers=1`、`n_input`、`n_hidden`、`n_output`、`act='gelu'`、`res=True`。`src/onescience/modules/layer/layers/Basic.py:22`

# key_dependencies

相关源码可见外部导入 `einops`、`numpy`、`scipy`、`sympy`、`timm`、`torch`、`torch_scatter`。

OneScience 内部导入包括 `onescience`、`onescience.models.layer`、`onescience.models.layers`、`onescience.models.meta`、`onescience.models.module`、`onescience.models.rnn`、`onescience.modules.mlp`。

# usage_and_risks

根据对应接口组织张量，核对特征轴、内核、归一化和后端。

- `Stan.forward` 条件 `x.shape[-1] != self.beta.shape[-1]` 成立时抛出 `ValueError`。`src/onescience/modules/layer/activations.py:40`
- `FourBodyInteraction` 构造阶段条件 `channels < 1 or hidden < 1` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:68`
- `FourBodyInteraction.forward` 条件 `edge_features.ndim != 2 or edge_features.shape[1] != self.channels` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:89`
- `FourBodyInteraction.forward` 条件 `edge_vectors.shape != (edge_features.shape[0], 3) or not edge_vectors.is_floating_point()` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:89`
- `FourBodyInteraction.forward` 条件 `quadruplets.ndim != 2 or quadruplets.shape[0] != 3 or quadruplets.dtype != torch.long` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:89`
- `build_quadruplet_indices` 条件 `edge_index.ndim != 2 or edge_index.shape[0] != 2 or edge_index.dtype != torch.long` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:7`
- `build_quadruplet_indices` 条件 `incoming_count.numel() != num_nodes or outgoing_count.numel() != num_nodes` 成立时抛出 `ValueError`。`src/onescience/modules/layer/four_body_interaction.py:7`
- `Stan.forward` 条件 `x.shape[-1] != self.beta.shape[-1]` 成立时抛出 `ValueError`。`src/onescience/modules/layer/layers/activations.py:40`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.neural-network-layers`。

- `src/onescience/modules/layer/activations.py`
- `src/onescience/modules/layer/evolution/module.py`
- `src/onescience/modules/layer/four_body_interaction.py`
- `src/onescience/modules/layer/generation/module.py`
- `src/onescience/modules/layer/gnn_layer.py`
- `src/onescience/modules/layer/layers/Basic.py`
- `src/onescience/modules/layer/layers/FFNO_Layers.py`
- `src/onescience/modules/layer/layers/GeoFNO_Projection.py`
- `src/onescience/modules/layer/layers/MWT_Layers.py`
- `src/onescience/modules/layer/layers/activations.py`
- `src/onescience/modules/layer/layers/attention_layers.py`
- `src/onescience/modules/layer/layers/conv_layers.py`
- `src/onescience/modules/layer/layers/dgm_layers.py`
- `src/onescience/modules/layer/layers/drop.py`
- `src/onescience/modules/layer/layers/fft.py`
- `src/onescience/modules/layer/layers/fourier_layers.py`
- `src/onescience/modules/layer/layers/fully_connected_layers.py`
- `src/onescience/modules/layer/layers/fused_silu.py`
- `src/onescience/modules/layer/layers/graph_vit_layers.py`
- `src/onescience/modules/layer/layers/interpolation.py`
- `src/onescience/modules/layer/layers/mlp_layers.py`
- `src/onescience/modules/layer/layers/resample_layers.py`
- `src/onescience/modules/layer/layers/siren_layers.py`
- `src/onescience/modules/layer/layers/spectral_layers.py`
- `src/onescience/modules/layer/layers/transformer_decoder.py`
- `src/onescience/modules/layer/layers/transformer_layers.py`
- `src/onescience/modules/layer/layers/weight_fact.py`
- `src/onescience/modules/layer/layers/weight_norm.py`
- `src/onescience/modules/layer/mlp/fully_connected.py`
- `src/onescience/modules/layer/rnn/rnn_one2many.py`
- `src/onescience/modules/layer/rnn/rnn_seq2seq.py`
- `src/onescience/modules/layer/unet_layer.py`
- `src/onescience/modules/layer/utils.py`

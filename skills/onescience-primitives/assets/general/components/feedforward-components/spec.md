# component_info

全连接、门控、超网络和分布式 MLP。

实现入口包括 `GroupEquivariantMLP2d`, `GroupEquivariantMLP3d`, `StandardMLP`, `FullyConnected`, `FullyConnectedNet`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先确定输出宽度和激活，再比较单进程与分片形状。

- `GroupEquivariantMLP2d.forward` 调用的对象成员包括 `mlp1`、`mlp2`。`src/onescience/modules/mlp/GMLP.py:58`
- `GroupEquivariantMLP3d.forward` 调用的对象成员包括 `mlp1`、`mlp2`。`src/onescience/modules/mlp/GMLP.py:115`
- `StandardMLP.forward` 调用的对象成员包括 `dropout_layers[i]`、`layers[i]`、`norm_layers[i]`、`activation`、`skip_connections[i]['gate']`、`skip_connections[i]['transform']`、`layers[-1]`、`output_activation`。`src/onescience/modules/mlp/MLP.py:348`
- `FullyConnected.forward` 调用的对象成员包括 `final_layer`。`src/onescience/modules/mlp/fully_connected.py:112`
- `FullyConnectedNet.forward` 调用的对象成员包括 `final_layer`。`src/onescience/modules/mlp/fully_connected.py:191`
- `DistributedMeshGraphMLP.forward` 调用的对象成员包括 `custom_silu_linear_forward`、`default_forward`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:200`

# input_schema

特征张量或用于超网络的条件输入。分布式分支接收相应的分片特征。

- `GroupEquivariantMLP2d.forward` 的形参包括 `x`。`src/onescience/modules/mlp/GMLP.py:58`
- `GroupEquivariantMLP3d.forward` 的形参包括 `x`。`src/onescience/modules/mlp/GMLP.py:115`
- `StandardMLP.forward` 的形参包括 `x`、`return_intermediate`。`src/onescience/modules/mlp/MLP.py:348`
- `FullyConnected.forward` 的形参包括 `x`。`src/onescience/modules/mlp/fully_connected.py:112`
- `FullyConnectedNet.forward` 的形参包括 `x`。`src/onescience/modules/mlp/fully_connected.py:191`
- `CustomSiLuLinearAutogradFunction.forward` 的形参包括 `ctx`、`features`、`weight`、`bias`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:26`
- `DistributedMeshGraphMLP.forward` 的形参包括 `x`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:200`
- `DistributedMeshGraphEdgeMLPConcat.forward` 的形参包括 `efeat`、`nfeat`、`graph`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:226`

# output_schema

投影、门控或生成的参数。

- `GroupEquivariantMLP2d.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/GMLP.py:58`
- `GroupEquivariantMLP3d.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/GMLP.py:115`
- `StandardMLP.forward` 的源码返回分支包括 `self.intermediate_outputs`、`x`。`src/onescience/modules/mlp/MLP.py:348`
- `FullyConnected.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/fully_connected.py:112`
- `FullyConnectedNet.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/fully_connected.py:191`
- `CustomSiLuLinearAutogradFunction.forward` 的源码返回分支包括 `out`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:26`
- `DistributedMeshGraphMLP.forward` 的源码返回分支包括 `self.custom_silu_linear_forward(x)`、`self.default_forward(x)`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:200`
- `DistributedMeshGraphEdgeMLPConcat.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:226`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `GroupEquivariantMLP2d` 的构造或函数参数包括 `in_channels`、`out_channels`、`mid_channels`、`last_layer=False`、`reflection=False`。`src/onescience/modules/mlp/GMLP.py:7`
- `GroupEquivariantMLP3d` 的构造或函数参数包括 `in_channels`、`out_channels`、`mid_channels`、`last_layer=False`、`reflection=False`。`src/onescience/modules/mlp/GMLP.py:65`
- `StandardMLP` 的构造或函数参数包括 `input_dim`、`hidden_dims`、`output_dim`、`activation='relu'`、`output_activation=None`、`dropout_rate=0.0`、`dropout_position='after'`、`norm_layer=None`、`norm_position='before'`。`src/onescience/modules/mlp/MLP.py:8`
- `SimpleMLP` 的构造或函数参数包括 `input_dim`、`hidden_dims`、`output_dim`、`activation='relu'`、`dropout_rate=0.0`。`src/onescience/modules/mlp/MLP.py:515`
- `DeepResMLP` 的构造或函数参数包括 `input_dim`、`hidden_dims`、`output_dim`、`activation='relu'`、`dropout_rate=0.1`。`src/onescience/modules/mlp/MLP.py:530`
- `FullyConnected` 的构造或函数参数包括 `in_features=512`、`layer_size=512`、`out_features=512`、`num_layers=6`、`activation_fn='silu'`、`adaptive_activations=False`、`weight_norm=False`、`skip_connections=False`、`weight_fact=False`。`src/onescience/modules/mlp/fully_connected.py:32`
- `FullyConnectedNet` 的构造或函数参数包括 `in_features=512`、`layer_size=512`、`out_features=512`、`num_layers=6`、`activation_fn='silu'`、`adaptive_activations=False`、`weight_norm=False`、`skip_connections=False`、`weight_fact=False`。`src/onescience/modules/mlp/fully_connected.py:126`
- `DistributedMeshGraphMLP` 的构造或函数参数包括 `input_dim`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=1`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`、`config=None`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:58`
- `DistributedMeshGraphEdgeMLPConcat` 的构造或函数参数包括 `efeat_dim=512`、`src_dim=512`、`dst_dim=512`、`output_dim=512`、`hidden_dim=512`、`hidden_layers=2`、`activation_fn=nn.SiLU()`、`norm_type='LayerNorm'`、`recompute_activation=False`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:206`

# key_dependencies

相关源码可见外部导入 `dgl`、`torch`。

OneScience 内部导入包括 `onescience`、`onescience.distributed.megatron`、`onescience.modules.equivariant`、`onescience.modules.layer`、`onescience.modules.utils`。

# usage_and_risks

明确通道宽度和激活，分布式实现同时核对张量分片。

- `FullyConnectedNet` 构造阶段断言 `len(layer_size) == num_layers`。`src/onescience/modules/mlp/fully_connected.py:126`
- `DistributedMeshGraphMLP` 构造阶段条件 `norm_type not in ['LayerNorm', 'TELayerNorm']` 成立时抛出 `ValueError`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:58`
- `DistributedMeshGraphMLP` 构造阶段条件 `norm_type == 'TELayerNorm' and (not te_imported)` 成立时抛出 `ValueError`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:58`
- `DistributedMeshGraphMLP` 构造阶段条件 `not isinstance(activation_fn, nn.SiLU)` 成立时抛出 `ValueError`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:58`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.feedforward-components`。

- `src/onescience/modules/mlp/GMLP.py`
- `src/onescience/modules/mlp/MLP.py`
- `src/onescience/modules/mlp/fully_connected.py`
- `src/onescience/modules/mlp/mesh_graph_distributed_mlp.py`

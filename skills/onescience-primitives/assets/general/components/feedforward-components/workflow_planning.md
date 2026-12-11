# description

全连接、门控、超网络和分布式 MLP。

# when_to_use

选择 `GroupEquivariantMLP2d`, `GroupEquivariantMLP3d`, `StandardMLP`, `FullyConnected`, `FullyConnectedNet` 所属实现时，需要按任务数据和预期输出核对下列条件。

先确定输出宽度和激活，再比较单进程与分片形状。

# inputs

特征张量或用于超网络的条件输入。分布式分支接收相应的分片特征。

`GroupEquivariantMLP2d.forward` 的形参包括 `x`。`src/onescience/modules/mlp/GMLP.py:58`

# outputs

投影、门控或生成的参数。

`GroupEquivariantMLP2d.forward` 的源码返回分支包括 `x`。`src/onescience/modules/mlp/GMLP.py:58`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 先确定输出宽度和激活，再比较单进程与分片形状。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

明确通道宽度和激活，分布式实现同时核对张量分片。

- `FullyConnectedNet` 构造阶段断言 `len(layer_size) == num_layers`。`src/onescience/modules/mlp/fully_connected.py:126`
- `DistributedMeshGraphMLP` 构造阶段条件 `norm_type not in ['LayerNorm', 'TELayerNorm']` 成立时抛出 `ValueError`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:58`
- `DistributedMeshGraphMLP` 构造阶段条件 `norm_type == 'TELayerNorm' and (not te_imported)` 成立时抛出 `ValueError`。`src/onescience/modules/mlp/mesh_graph_distributed_mlp.py:58`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`GroupEquivariantMLP2d.forward` 的形参包括 `x`。`src/onescience/modules/mlp/GMLP.py:58`

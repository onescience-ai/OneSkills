# description

用序列 mask、注意力或图聚合将变长表示池化。

# when_to_use

token 池化适合逐序列聚合，Set2Set 面向图节点或集合。分别确定 padding 和 batch 分段。

# inputs

序列 token 或图节点及其 mask 或 batch 索引。

`RNNClusterPooling.forward` 的形参包括 `V`、`clusters`、`positional_encoding`、`cluster_mask`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:54`

# outputs

序列级、图级或集合级表征。

`OnePooling.forward` 的源码返回分支包括 `self.pooler(*args, **kwargs)`。`src/onescience/modules/pooling/onepooling.py:25`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 用带 padding 或批内大小不同的样本检查聚合轴及空集合处理。
3. 用只含有效 token 的例子和加入 padding 的等价例子检查掩码，再核对节点重排结果。

# constraints

分别核对 padding 与 batch 索引的语义，以及空集合行为。

- `Set2Set` 构造阶段条件 `in_channels < 1 or processing_steps < 1 or num_layers < 1` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:7`
- `Set2Set.forward` 条件 `features.ndim != 2 or features.shape[1] != self.in_channels` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:24`
- `Set2Set.forward` 条件 `batch.shape != (features.shape[0],) or batch.dtype != torch.long` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:24`

# next_phase_recommendation

读取输出宽度和 batch 顺序，空集合用具体实现的约定处理。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`RNNClusterPooling.forward` 的形参包括 `V`、`clusters`、`positional_encoding`、`cluster_mask`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:54`

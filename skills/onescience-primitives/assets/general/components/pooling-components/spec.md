# component_info

用序列 mask、注意力或图聚合将变长表示池化。

实现入口包括 `OnePooling`, `RNNClusterPooling`, `Set2Set`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

用带 padding 或批内大小不同的样本检查聚合轴及空集合处理。

- `OnePooling.forward` 调用的对象成员包括 `pooler`。`src/onescience/modules/pooling/onepooling.py:25`
- `RNNClusterPooling.forward` 调用的对象成员包括 `rnn_pooling`、`linear_rnn`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:54`
- `Set2Set.forward` 调用的对象成员包括 `lstm`。`src/onescience/modules/pooling/set2set.py:24`

# input_schema

序列 token 或图节点及其 mask 或 batch 索引。

- `RNNClusterPooling.forward` 的形参包括 `V`、`clusters`、`positional_encoding`、`cluster_mask`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:54`
- `Set2Set.forward` 的形参包括 `features`、`batch`、`batch_size`。`src/onescience/modules/pooling/set2set.py:24`

# output_schema

序列级、图级或集合级表征。

- `OnePooling.forward` 的源码返回分支包括 `self.pooler(*args, **kwargs)`。`src/onescience/modules/pooling/onepooling.py:25`
- `RNNClusterPooling.forward` 的源码返回分支包括 `W`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:54`
- `Set2Set.forward` 的源码返回分支包括 `zeros + features.sum() * 0`、`query_readout.masked_fill(nonempty.eq(0).unsqueeze(-1), 0)`。`src/onescience/modules/pooling/set2set.py:24`

# parameters

记录 padding mask 或节点 batch 索引。部分构造器可指定宽度及归约迭代步。

- `OnePooling` 的构造或函数参数包括 `style`。`src/onescience/modules/pooling/onepooling.py:13`
- `RNNClusterPooling` 的构造或函数参数包括 `w_size`、`pos_length`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:5`
- `Set2Set` 的构造或函数参数包括 `in_channels`、`processing_steps=3`、`num_layers=1`。`src/onescience/modules/pooling/set2set.py:7`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules`、`onescience.modules._lazy`。

# usage_and_risks

分别核对 padding 与 batch 索引的语义，以及空集合行为。

- `Set2Set` 构造阶段条件 `in_channels < 1 or processing_steps < 1 or num_layers < 1` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:7`
- `Set2Set.forward` 条件 `features.ndim != 2 or features.shape[1] != self.in_channels` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:24`
- `Set2Set.forward` 条件 `batch.shape != (features.shape[0],) or batch.dtype != torch.long` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:24`
- `Set2Set.forward` 条件 `batch.device != features.device` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/set2set.py:24`

读取输出宽度和 batch 顺序，空集合用具体实现的约定处理。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.pooling-components`。

- `src/onescience/modules/pooling/onepooling.py`
- `src/onescience/modules/pooling/rnn_cluster_pooling.py`
- `src/onescience/modules/pooling/set2set.py`

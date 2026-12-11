# launch

按数据类型选择图节点池化或时序聚合。Set2Set 依赖节点批编号，时序分支要按上层布局提供序列权重或掩码。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.pooling.onepooling import OnePooling
from onescience.modules.pooling.set2set import Set2Set
from onescience.modules.pooling.rnn_cluster_pooling import RNNClusterPooling

print("onescience.modules.pooling.onepooling.OnePooling", inspect.signature(OnePooling))
print("onescience.modules.pooling.onepooling.OnePooling.forward", inspect.signature(OnePooling.forward))
print("onescience.modules.pooling.set2set.Set2Set", inspect.signature(Set2Set))
print("onescience.modules.pooling.set2set.Set2Set.forward", inspect.signature(Set2Set.forward))
print("onescience.modules.pooling.rnn_cluster_pooling.RNNClusterPooling", inspect.signature(RNNClusterPooling))
print("onescience.modules.pooling.rnn_cluster_pooling.RNNClusterPooling.forward", inspect.signature(RNNClusterPooling.forward))
PY
```

# input_schema

Set2Set 使用图节点与 batch 归属，序列分支按对应布局提供 token 和有效位。RNNClusterPooling 的时序轴由父模型设定。

# runtime_interfaces

OnePooling 透传给具体算法。Set2Set 给出图级或集合级向量，时序分支给出其定义的聚合表示。

- `modules.pooling.onepooling.OnePooling` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/pooling/onepooling.py:13`
- `modules.pooling.set2set.Set2Set` 的调用边界为 `forward(self, features: Tensor, batch: Tensor | None=None, batch_size: int | None=None)`。`src/onescience/modules/pooling/set2set.py:7`
- `modules.pooling.rnn_cluster_pooling.RNNClusterPooling` 的调用边界为 `forward(self, V, clusters, positional_encoding, cluster_mask)`。`src/onescience/modules/pooling/rnn_cluster_pooling.py:5`

# main_functions

图池化在每个 batch 分段内聚合节点，序列路径根据有效 token 或时序状态聚合。

# execution_resources

需要 PyTorch 与选定图后端。用有不同节点数、可选 padding 的小批检查各段对应关系。

# operation_limits

确认空图或全部被遮蔽样本如何处理。取回结果时使用所选实现的输出宽度与批次顺序。

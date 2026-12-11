# description

ORB 的原子图分段规约算子。

# when_to_use

需要把原子或边量合并到结构或节点时使用分段归约，先确认 index 对应的目标域。

# inputs

节点或边数值、段索引和目标段数。

`aggregate_nodes` 的形参包括 `tensor`、`n_node`、`reduction`、`deterministic`。`src/onescience/modules/layer/orb/segment_ops.py:6`

# outputs

按段进行求和、均值或所选规约后的张量。

`aggregate_nodes` 的源码返回分支包括 `scatter_sum(tensor, segments, dim=0, dim_size=count)`、`scatter_mean(tensor, segments, n_node, dim=0, dim_size=count)`、`segment_max(tensor, segments, num_segments=count)`。`src/onescience/modules/layer/orb/segment_ops.py:6`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先用含空段或不同计数的小图检查聚合，再接入原子图模型。
3. 使用包含重复索引和空段的样例和逐段基准对照，检查输出长度与位置。

# constraints

段索引和目标输出大小由上游原子图提供。

# next_phase_recommendation

段索引的整数类型、末端编号和输出大小需与消费模型配套。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`aggregate_nodes` 的形参包括 `tensor`、`n_node`、`reduction`、`deterministic`。`src/onescience/modules/layer/orb/segment_ops.py:6`

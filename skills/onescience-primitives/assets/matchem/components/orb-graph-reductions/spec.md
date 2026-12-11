# component_info

ORB 的原子图分段规约算子。

实现入口包括 `aggregate_nodes`, `segment_sum`, `segment_max`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先用含空段或不同计数的小图检查聚合，再接入原子图模型。

# input_schema

节点或边数值、段索引和目标段数。

- `aggregate_nodes` 的形参包括 `tensor`、`n_node`、`reduction`、`deterministic`。`src/onescience/modules/layer/orb/segment_ops.py:6`
- `segment_sum` 的形参包括 `data`、`segment_ids`、`num_segments`。`src/onescience/modules/layer/orb/segment_ops.py:54`
- `segment_max` 的形参包括 `data`、`segment_ids`、`num_segments`。`src/onescience/modules/layer/orb/segment_ops.py:59`

# output_schema

按段进行求和、均值或所选规约后的张量。

- `aggregate_nodes` 的源码返回分支包括 `scatter_sum(tensor, segments, dim=0, dim_size=count)`、`scatter_mean(tensor, segments, n_node, dim=0, dim_size=count)`、`segment_max(tensor, segments, num_segments=count)`。`src/onescience/modules/layer/orb/segment_ops.py:6`
- `segment_sum` 的源码返回分支包括 `scatter_sum(data, segment_ids, dim=0, dim_size=num_segments)`。`src/onescience/modules/layer/orb/segment_ops.py:54`
- `segment_max` 的源码返回分支包括 `scatter_max(data, segment_ids, dim=0, dim_size=num_segments)`。`src/onescience/modules/layer/orb/segment_ops.py:59`

# parameters

按算子选择归约维、段索引和目标段数。

- `aggregate_nodes` 的构造或函数参数包括 `reduction='mean'`、`tensor`、`n_node`、`deterministic=False`。`src/onescience/modules/layer/orb/segment_ops.py:6`
- `segment_sum` 的构造或函数参数包括 `data`、`segment_ids`、`num_segments`。`src/onescience/modules/layer/orb/segment_ops.py:54`
- `segment_max` 的构造或函数参数包括 `data`、`segment_ids`、`num_segments`。`src/onescience/modules/layer/orb/segment_ops.py:59`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

段索引和目标输出大小由上游原子图提供。

段索引的整数类型、末端编号和输出大小需与消费模型配套。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.components.orb-graph-reductions`。

- `src/onescience/modules/layer/orb/segment_ops.py`

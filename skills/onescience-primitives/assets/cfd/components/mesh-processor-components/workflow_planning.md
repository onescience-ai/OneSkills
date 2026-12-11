# description

多尺度网格处理与按 style 分发。

# when_to_use

图层级及跨层节点映射齐全时选择多尺度 processor，固定图任务用原样式进行普通消息处理。

# inputs

图节点、边特征与多尺度图层级。

`BistrideGraphMessagePassing.forward` 的形参包括 `h`、`m_ids`、`m_gs`、`pos`。`src/onescience/modules/processor/bistride_processor.py:55`

# outputs

经图消息传递处理后的节点或边表示。

`BistrideGraphMessagePassing.forward` 的源码返回分支包括 `h`。`src/onescience/modules/processor/bistride_processor.py:55`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 保持粗细层级间映射一致，验证下采样后再上采样的索引。
3. 先用小图检查 node/edge 组织、上下采样顺序及恢复索引，继而检测分区交接张量。

# constraints

压缩和恢复使用一致的节点集合、图层级和采样索引。

# next_phase_recommendation

缺层级或粗细索引时，先重建图数据契约再替换处理器。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`BistrideGraphMessagePassing.forward` 的形参包括 `h`、`m_ids`、`m_gs`、`pos`。`src/onescience/modules/processor/bistride_processor.py:55`

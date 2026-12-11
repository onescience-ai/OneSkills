# description

Xihe 特征组注意力、融合层、MLP 和分布式 Transformer。

# when_to_use

选择 `DistributedFeatureGroupingAttention`, `DistributedFeatureUngroupingAttention`, `FeatureGroupingAttention`, `FeatureUngroupingAttention`, `change_mask` 所属实现时，需要按任务数据和预期输出核对下列条件。

沿消费者核对特征组和窗口，分布式路线同步检查张量分片。

# inputs

按组编码的气象变量特征和可选分布式上下文。

`DistributedFeatureGroupingAttention.forward` `obj` 中直接读取 `x`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`

# outputs

经组内或组间处理后的特征。

`DistributedFeatureGroupingAttention.forward` 的源码返回分支包括 None、`G_prime`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 沿消费者核对特征组和窗口，分布式路线同步检查张量分片。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

核对特征组顺序及跨阶段的布局，分布式分支使用同一通信配置。

- `DistributedFeatureGroupingAttention.forward` 断言 `mask_tokens.shape == (B, N)`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`
- `FeatureGroupingAttention.forward` 断言 `mask_tokens.shape == (B, N)`。`src/onescience/modules/attention/xihefeaturegroupattention.py:69`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`DistributedFeatureGroupingAttention.forward` `obj` 中直接读取 `x`。`src/onescience/modules/attention/xihedistributedfeaturegroupattention.py:48`

# description

注意力实现包括标准多头、线性、Nyström、窗口、通道注意力和加速封装。

# when_to_use

按数据布局区分规则窗口、地球网格、稀疏点及序列。线性和 Nyström 路线通常不能沿用带完整权重矩阵的下游接口。

# inputs

序列或网格 token 和该实现定义的掩码。通道注意力接收卷积布局。

`ChannelAttention2d.forward` 的形参包括 `x`。`src/onescience/modules/attention/cbam.py:32`

# outputs

更新后的特征或注意力权重，取决于所选算子。

`ChannelAttention2d.forward` 的源码返回分支包括 `x * gates.sigmoid()`。`src/onescience/modules/attention/cbam.py:32`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 按全局、窗口、地球网格或近似注意力挑选模块。用有 mask 的同一输入验证输出形状和数值。
3. 分别构造无掩码、有 padding 与窗口边界样本，对照输入输出 token 排列。若模块返回权重，再核对头数及 query/key 轴。

# constraints

按实现选择 token 轴、mask 及注意力返回形式。融合后端的可用性由设备和构建环境决定。

- `ChannelAttention2d.forward` 条件 `x.ndim != 4 or x.shape[1] != self.channels` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cbam.py:32`
- `SpatialAttention2d` 构造阶段条件 `kernel_size % 2 == 0` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cbam.py:40`
- `SpatialAttention2d.forward` 条件 `x.ndim != 4 or x.shape[1] < 1` 成立时抛出 `ValueError`。`src/onescience/modules/attention/cbam.py:52`

# next_phase_recommendation

同名称的 attention 参数不保证同义。窗口实现需匹配窗口切分与还原，物理注意力需匹配空间形状或点组织。

# fallback

融合内核不可用时，选择契约相同的常规实现并对比 mask 与权重输出。

入口不匹配时，从首个失败形参或字段追到实际实现。`ChannelAttention2d.forward` 的形参包括 `x`。`src/onescience/modules/attention/cbam.py:32`

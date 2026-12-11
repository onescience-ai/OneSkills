# description

FuXi 模型的网格和窗口辅助函数。

# when_to_use

选择 `get_pad3d`, `get_pad2d` 所属实现时，需要按任务数据和预期输出核对下列条件。

用同一 patch 与窗口配置做划分到恢复的往返检查。

# inputs

天气网格及窗口配置，视辅助函数输入。

`get_pad3d` 的形参包括 `input_resolution`、`window_size`。`src/onescience/modules/func_utils/fuxi_utils.py:4`

# outputs

窗口划分、恢复或相关的索引结果。

`get_pad3d` 的源码返回分支包括 元组 `(padding_left, padding_right, padding_top, padding_bottom, padding_front, padding_back)`。`src/onescience/modules/func_utils/fuxi_utils.py:4`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 用同一 patch 与窗口配置做划分到恢复的往返检查。
3. 分别记录单步、递推和有效区域的结果，按任务选择误差或集合校准指标。

# constraints

使用配套 patch、窗口和张量轴。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`get_pad3d` 的形参包括 `input_resolution`、`window_size`。`src/onescience/modules/func_utils/fuxi_utils.py:4`

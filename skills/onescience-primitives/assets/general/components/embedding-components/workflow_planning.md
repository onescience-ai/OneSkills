# description

为坐标、时间步、随机 mask 和场值构建嵌入。

# when_to_use

选择 `CalendarTimeEncoding`, `FourierPosEmbedding`, `replace_use_unconditional_embedding`, `get_use_unconditional_embedding`, `tensor_is_not_nan` 所属实现时，需要按任务数据和预期输出核对下列条件。

核对输入坐标单位和时间尺度，在同一 token 布局下检查输出宽度及 mask 对齐。

# inputs

按实现提供坐标、时间、掩码、网格或观测点及其场值。

`CalendarTimeEncoding.forward` 的形参包括 `fields`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`

# outputs

供主干使用的嵌入或采样表征。

`CalendarTimeEncoding.forward` 的源码返回分支包括 `(encoded * present.unsqueeze(-1)).flatten(-2)`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 核对输入坐标单位和时间尺度，在同一 token 布局下检查输出宽度及 mask 对齐。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

归一化和 token 布局由模型定义。替换时间嵌入前核对物理时间单位。

- `CalendarTimeEncoding` 构造阶段条件 `isinstance(harmonics, bool) or not isinstance(harmonics, int) or harmonics < 1` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/calendar_time_encoding.py:16`
- `CalendarTimeEncoding.forward` 条件 `fields.ndim < 1 or fields.shape[-1] != self.periods.numel()` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`
- `CalendarTimeEncoding.forward` 条件 `torch.isinf(fields).any()` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`CalendarTimeEncoding.forward` 的形参包括 `fields`。`src/onescience/modules/embedding/calendar_time_encoding.py:44`

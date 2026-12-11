# description

模型共用的几何和张量变换辅助接口。

# when_to_use

选择 `reshape_irreps`, `tp_out_irreps_with_instructions`, `linear_out_irreps` 所属实现时，需要按任务数据和预期输出核对下列条件。

根据消费者确定单位和坐标顺序，选取可对照的简单几何核对索引与缓存。

# inputs

网格几何、节点位置、索引或张量形状，按辅助函数给定。

`reshape_irreps.forward` 的形参包括 `tensor`。`src/onescience/modules/func_utils/mace_irreps_tools.py:80`

# outputs

相应的几何索引、变换或模型辅助数据。

`reshape_irreps.forward` 的源码返回分支包括 `torch.cat(out, dim=-1)`、`torch.cat(out, dim=-2)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:80`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 根据消费者确定单位和坐标顺序，选取可对照的简单几何核对索引与缓存。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

调用方规定单位、坐标轴、数据类型和缓存范围。

- `linear_out_irreps` 条件 `not found` 成立时抛出 `RuntimeError`。`src/onescience/modules/func_utils/mace_irreps_tools.py:47`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`reshape_irreps.forward` 的形参包括 `tensor`。`src/onescience/modules/func_utils/mace_irreps_tools.py:80`

# description

全连接层及其统一分发入口。

# when_to_use

选择 `FCLayer`, `Conv1dFCLayer`, `Conv2dFCLayer`, `OneFC` 所属实现时，需要按任务数据和预期输出核对下列条件。

核对激活、宽度与初始化，先做最小输入的 shape 对齐。

# inputs

末维匹配输入宽度的特征张量。

`FCLayer.forward` 的形参包括 `x`。`src/onescience/modules/fc/fclayer.py:69`

# outputs

按构造配置投影到目标宽度的特征。

`FCLayer.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fc/fclayer.py:69`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 核对激活、宽度与初始化，先做最小输入的 shape 对齐。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

核对特征轴、激活和模型宽度。

- `FCLayer` 构造阶段条件 `weight_norm and weight_fact` 成立时抛出 `ValueError`。`src/onescience/modules/fc/fclayer.py:11`
- `Conv1dFCLayer` 构造阶段条件 `weight_norm` 成立时抛出 `NotImplementedError`。`src/onescience/modules/fc/fclayer.py:118`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`FCLayer.forward` 的形参包括 `x`。`src/onescience/modules/fc/fclayer.py:69`

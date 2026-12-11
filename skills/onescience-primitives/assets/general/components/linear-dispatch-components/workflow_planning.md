# description

线性组件的 style 分发和特定线性算子。

# when_to_use

选择 `OneLinear` 所属实现时，需要按任务数据和预期输出核对下列条件。

查所选线性实现的参数共享和初始化逻辑，再检查输入及输出宽度。

# inputs

末维特征与线性 style 对应的构造参数。

记录分支选择、张量布局、设备与数据类型。

# outputs

线性变换后的特征。

`OneLinear.forward` 的源码返回分支包括 `self.Linear(*args, **kwargs)`。`src/onescience/modules/linear/onelinear.py:26`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 查所选线性实现的参数共享和初始化逻辑，再检查输入及输出宽度。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

检查输入输出宽度、参数初始化以及子类接口。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

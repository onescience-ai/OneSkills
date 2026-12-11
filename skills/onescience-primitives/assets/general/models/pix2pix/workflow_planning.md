# description

Pix2Pix 模块提供带残差块的条件图到图映射。

# when_to_use

成对条件场到目标网格的生成任务使用，构造维数和通道须匹配训练布局。

# inputs

与 in_channels 和构造维度相符的条件图或网格张量。

`Pix2Pix.forward` 的形参包括 `input`。`src/onescience/models/pix2pix/pix2pix.py:199`

# outputs

由生成器尾部映射得到的同任务目标网格。

`Pix2Pix.forward` 的源码返回分支包括 `y`。`src/onescience/models/pix2pix/pix2pix.py:199`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 先按训练变体检查输入通道和空间大小，再在成对条件和目标上测试生成器映射。
3. 用相同空间大小的条件和目标验证映射结果。空间维数变化时检查编码和反卷积后的大小。

# constraints

调用时核对通道数、输入网格及归一化。训练环境负责提供数据配对及相应损失。

- `Pix2Pix` 构造阶段条件 `not (n_blocks >= 0 and n_downsampling >= 0 and (n_upsampling >= 0))` 成立时抛出 `ValueError`。`src/onescience/models/pix2pix/pix2pix.py:31`
- `Pix2Pix` 构造阶段条件 `padding_type not in ['reflect', 'zero', 'replicate']` 成立时抛出 `ValueError`。`src/onescience/models/pix2pix/pix2pix.py:31`

# next_phase_recommendation

修改输入输出通道或下采样层数时校验所有尺度的大小，并记录可比较的归一化。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`Pix2Pix.forward` 的形参包括 `input`。`src/onescience/models/pix2pix/pix2pix.py:199`

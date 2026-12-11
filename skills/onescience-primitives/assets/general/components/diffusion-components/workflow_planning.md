# description

统一扩散组件分发及扩散损失和采样调用。

# when_to_use

选择 `DiffusionModule`, `OneDiffusion` 所属实现时，需要按任务数据和预期输出核对下列条件。

按训练的噪声参数化选择模块，对齐所用尺度和条件轴，再以固定噪声比较一步更新。

# inputs

带噪特征、时间或噪声尺度及可选条件输入。

`DiffusionModule.forward` 的形参包括 `x_noisy`、`t_hat_noise_level`、`input_feature_dict`、`s_inputs`、`s_trunk`、`z_trunk`、`inplace_safe`、`chunk_size`、`use_conditioning`。`src/onescience/modules/diffusion/diffusionmodule.py:237`

# outputs

去噪、损失或采样结果，按选定模块读取。

`DiffusionModule.forward` 的源码返回分支包括 `x_denoised`。`src/onescience/modules/diffusion/diffusionmodule.py:237`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 按训练的噪声参数化选择模块，对齐所用尺度和条件轴，再以固定噪声比较一步更新。
3. 小样本先检查输出轴、dtype 和条件分支，再在真实输入的形状范围上验证。

# constraints

匹配模型的噪声参数化、时间标度和条件通道。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`DiffusionModule.forward` 的形参包括 `x_noisy`、`t_hat_noise_level`、`input_feature_dict`、`s_inputs`、`s_trunk`、`z_trunk`、`inplace_safe`、`chunk_size`、`use_conditioning`。`src/onescience/modules/diffusion/diffusionmodule.py:237`

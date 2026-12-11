# component_info

统一扩散组件分发及扩散损失和采样调用。

实现入口包括 `DiffusionModule`, `OneDiffusion`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按训练的噪声参数化选择模块，对齐所用尺度和条件轴，再以固定噪声比较一步更新。

- `DiffusionModule.forward` 调用的对象成员包括 `f_forward`。`src/onescience/modules/diffusion/diffusionmodule.py:237`
- `OneDiffusion.forward` 调用的对象成员包括 `Diffusion`。`src/onescience/modules/diffusion/onediffusion.py:43`

# input_schema

带噪特征、时间或噪声尺度及可选条件输入。

- `DiffusionModule.forward` 的形参包括 `x_noisy`、`t_hat_noise_level`、`input_feature_dict`、`s_inputs`、`s_trunk`、`z_trunk`、`inplace_safe`、`chunk_size`、`use_conditioning`。`src/onescience/modules/diffusion/diffusionmodule.py:237`

# output_schema

去噪、损失或采样结果，按选定模块读取。

- `DiffusionModule.forward` 的源码返回分支包括 `x_denoised`。`src/onescience/modules/diffusion/diffusionmodule.py:237`
- `OneDiffusion.forward` 的源码返回分支包括 `self.Diffusion(*args, **kwargs)`。`src/onescience/modules/diffusion/onediffusion.py:43`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `DiffusionModule` 的构造或函数参数包括 `atom_encoder={'n_blocks': 3, 'n_heads': 4}`、`transformer={'n_blocks': 24, 'n_heads': 16, 'drop_path_rate': 0}`、`atom_decoder={'n_blocks': 3, 'n_heads': 4}`、`sigma_data=16.0`、`c_atom=128`、`c_atompair=16`、`c_token=768`、`c_s=384`、`c_z=128`。`src/onescience/modules/diffusion/diffusionmodule.py:5`
- `OneDiffusion` 的构造或函数参数包括 `style`。`src/onescience/modules/diffusion/onediffusion.py:22`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

匹配模型的噪声参数化、时间标度和条件通道。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.diffusion-components`。

- `src/onescience/modules/diffusion/diffusionmodule.py`
- `src/onescience/modules/diffusion/onediffusion.py`

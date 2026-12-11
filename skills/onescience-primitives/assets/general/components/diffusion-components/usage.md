# launch

先由父模型选定 style、噪声向量或标量所用标度及条件输入。组件负责扩散内部步骤，输出键由所选父模型读取。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.diffusion.diffusionmodule import DiffusionModule
from onescience.modules.diffusion.onediffusion import OneDiffusion

print("onescience.modules.diffusion.diffusionmodule.DiffusionModule", inspect.signature(DiffusionModule))
print("onescience.modules.diffusion.diffusionmodule.DiffusionModule.forward", inspect.signature(DiffusionModule.forward))
print("onescience.modules.diffusion.onediffusion.OneDiffusion", inspect.signature(OneDiffusion))
print("onescience.modules.diffusion.onediffusion.OneDiffusion.forward", inspect.signature(OneDiffusion.forward))
PY
```

# input_schema

噪声张量、时间或 sigma、条件张量的 shape 由父模型的参数化定义。OneDiffusion 根据 style 接收相应构造参数。

# runtime_interfaces

OneDiffusion.forward 将实参传给内部算子。DiffusionModule 的输出由父模型按选定模式解释，先核对它代表噪声还是还原场。

- `modules.diffusion.diffusionmodule.DiffusionModule` 的调用边界为 `x_noisy`、`t_hat_noise_level`、`input_feature_dict`、`s_inputs`、`s_trunk`、`z_trunk`、`inplace_safe`、`chunk_size` 等项。`src/onescience/modules/diffusion/diffusionmodule.py:5`
- `modules.diffusion.onediffusion.OneDiffusion` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/diffusion/onediffusion.py:22`

# main_functions

内部去噪网络按时间或噪声尺度调节特征。条件拼接或条件编码之前由上游准备相同的空间及通道布局。

# execution_resources

需要 PyTorch 和对应子模型的依赖。每步内存由批量和空间规格决定，整体耗时随采样步数增长。

# operation_limits

同名时间参数在不同预条件里含义可能不同。替换模块时同时确认训练噪声、条件缺省以及采样器预期输出。

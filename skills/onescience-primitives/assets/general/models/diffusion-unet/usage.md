# launch

先选择与权重一致的 U-Net 与预条件。EDMPrecond 消费噪声尺度 sigma，条件张量的宽度由具体包装器匹配。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.diffusion.song_unet import SongUNet
from onescience.models.diffusion.dhariwal_unet import DhariwalUNet
from onescience.models.diffusion.preconditioning import EDMPrecond

print("onescience.models.diffusion.song_unet.SongUNet", inspect.signature(SongUNet))
print("onescience.models.diffusion.song_unet.SongUNet.forward", inspect.signature(SongUNet.forward))
print("onescience.models.diffusion.dhariwal_unet.DhariwalUNet", inspect.signature(DhariwalUNet))
print("onescience.models.diffusion.dhariwal_unet.DhariwalUNet.forward", inspect.signature(DhariwalUNet.forward))
print("onescience.models.diffusion.preconditioning.EDMPrecond", inspect.signature(EDMPrecond))
print("onescience.models.diffusion.preconditioning.EDMPrecond.forward", inspect.signature(EDMPrecond.forward))
PY
```

# input_schema

去噪器读带噪规则场及噪声条件，类别或条件场由选定 Song/Dhariwal 与预条件分支定义。超分辨率分支需对齐粗场和目标格点。

# runtime_interfaces

网络类前向返回原始模型输出，VP/VE/iDDPM/EDM 包装器改变噪声标度和返回语义。由相应采样器消费该包装器。

- `models.diffusion.song_unet.SongUNet` 的调用边界为 `forward(self, x, noise_labels, class_labels, global_index=None, augment_labels=None)`。`src/onescience/models/diffusion/song_unet.py:45`
- `models.diffusion.dhariwal_unet.DhariwalUNet` 的调用边界为 `forward(self, x, noise_labels, class_labels, augment_labels=None)`。`src/onescience/models/diffusion/dhariwal_unet.py:42`
- `models.diffusion.preconditioning.EDMPrecond` 的调用边界为 `forward(self, x, sigma, class_labels=None, force_fp32=False, **model_kwargs)`。`src/onescience/models/diffusion/preconditioning.py:528`

# main_functions

时间或 sigma 经过嵌入调节各尺度层。EDMPrecond 对输入和输出执行噪声相关缩放，并与输入残差相加。

# execution_resources

需要 PyTorch 和对应实现依赖，例如 nvtx。多尺度特征、条件图及采样步数影响显存和耗时。

# operation_limits

噪声参数化、条件通道和 checkpoint 必须一起切换。同一 sigma 数值在不同包装中不代表同一训练时间。

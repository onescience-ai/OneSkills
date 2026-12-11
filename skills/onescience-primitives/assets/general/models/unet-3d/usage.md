# launch

三维 U-Net 由输入通道、多尺度池化和 skip 路径决定可接受体网格。直接使用模型类，组件由编码和解码路径组装。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.unet.unet import UNet
from onescience.models.unet.unet import EncoderBlock
from onescience.models.unet.unet import DecoderBlock

print("onescience.models.unet.unet.UNet", inspect.signature(UNet))
print("onescience.models.unet.unet.UNet.forward", inspect.signature(UNet.forward))
print("onescience.models.unet.unet.EncoderBlock", inspect.signature(EncoderBlock))
print("onescience.models.unet.unet.EncoderBlock.forward", inspect.signature(EncoderBlock.forward))
print("onescience.models.unet.unet.DecoderBlock", inspect.signature(DecoderBlock))
print("onescience.models.unet.unet.DecoderBlock.forward", inspect.signature(DecoderBlock.forward))
PY
```

# input_schema

输入为 (B,C,D,H,W) 体场，通道与 in_channels 一致。各级池化后的空间尺寸需与解码端上采样和 skip 级配套。

# runtime_interfaces

UNet.forward 返回规则体网格预测。EncoderBlock 和 DecoderBlock 由模型组装，分别产生尺度表示和恢复后的特征。

- `models.unet.unet.UNet` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/unet/unet.py:405`
- `models.unet.unet.EncoderBlock` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/unet/unet.py:248`
- `models.unet.unet.DecoderBlock` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/unet/unet.py:311`

# main_functions

三维卷积提取特征，池化压缩空间；解码器经反卷积及 skip 恢复体网格，最后投影至目标通道。

# execution_resources

需要 PyTorch。空间分辨率、每级通道和保留 skip 的尺度数量影响内存。可先用小整除体网格检查尺寸。

# operation_limits

改变池化或反卷积步长后逐级检查三条空间轴。形状对齐后仍需确认输入输出的体素量纲和通道顺序。

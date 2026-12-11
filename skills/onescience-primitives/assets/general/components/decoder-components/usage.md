# launch

由上层编码器和解码器共同规定特征宽度。GraphViT 路线检查节点索引或图层级，U-Net 路线提供正确尺度的跳连。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.decoder.graphvit_decoder import GraphViTDecoder
from onescience.modules.decoder.unet_decoder import UNetDecoder2D

print("onescience.modules.decoder.graphvit_decoder.GraphViTDecoder", inspect.signature(GraphViTDecoder))
print("onescience.modules.decoder.graphvit_decoder.GraphViTDecoder.forward", inspect.signature(GraphViTDecoder.forward))
print("onescience.modules.decoder.unet_decoder.UNetDecoder2D", inspect.signature(UNetDecoder2D))
print("onescience.modules.decoder.unet_decoder.UNetDecoder2D.forward", inspect.signature(UNetDecoder2D.forward))
PY
```

# input_schema

UNetDecoder 各维实现接收编码尺度特征及相应 skip，GraphViTDecoder 接收与构图、节点位置配套的图特征。

# runtime_interfaces

UNetDecoder1D/2D/3D 恢复目标空间分辨率，GraphViTDecoder 按节点或空间映射组织读出。由编码器与任务模型提供中间输入。

- `modules.decoder.graphvit_decoder.GraphViTDecoder` 的调用边界为 `forward(self, W, V, clusters, positional_encoding, edges, E)`。`src/onescience/modules/decoder/graphvit_decoder.py:6`
- `modules.decoder.unet_decoder.UNetDecoder2D` 的调用边界为 `forward(self, features)`。`src/onescience/modules/decoder/unet_decoder.py:50`

# main_functions

U-Net 根据级别上采样、拼接或更新 skip。图解码器依映射和节点表示恢复场。

# execution_resources

需要 PyTorch。图分支还依赖对应图扩展及构图环境；上采样时高分辨率特征占据主要内存。

# operation_limits

编码器的尺度数、通道和 skip 顺序必须匹配。图节点索引在上采样后用目标节点表复核。

# launch

选择与解码器配套的层级表征。GraphViT 使用其图和节点特征契约，U-Net 的尺度特征供对应跳连读取。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.encoder.graphvit_encoder import GraphViTEncoder
from onescience.modules.encoder.unet_encoder import UNetEncoder2D

print("onescience.modules.encoder.graphvit_encoder.GraphViTEncoder", inspect.signature(GraphViTEncoder))
print("onescience.modules.encoder.graphvit_encoder.GraphViTEncoder.forward", inspect.signature(GraphViTEncoder.forward))
print("onescience.modules.encoder.unet_encoder.UNetEncoder2D", inspect.signature(UNetEncoder2D))
print("onescience.modules.encoder.unet_encoder.UNetEncoder2D.forward", inspect.signature(UNetEncoder2D.forward))
PY
```

# input_schema

GraphViTEncoder 使用图、节点和需要的几何或边特征。UNetEncoder1D/2D/3D 读取通道优先场，空间 rank 跟模型一致。

# runtime_interfaces

编码器由完整模型配置。GraphViT 返回供图解码的表示，U-Net 返回按级组织的尺度特征供 skip 路径使用。

- `modules.encoder.graphvit_encoder.GraphViTEncoder` 的调用边界为 `forward(self, mesh_pos, edges, states, node_type, pos_enc)`。`src/onescience/modules/encoder/graphvit_encoder.py:6`
- `modules.encoder.unet_encoder.UNetEncoder2D` 的调用边界为 `forward(self, x)`。`src/onescience/modules/encoder/unet_encoder.py:54`

# main_functions

GraphViT 使用图索引和节点特征做层级编码。U-Net 在多层卷积与下采样中保留恢复所需尺度。

# execution_resources

需要 PyTorch，图路线使用其图扩展及几何输入。主要内存来自多尺度特征和图边中间量。

# operation_limits

解码器需和编码器配对，层级、节点顺序和通道不能仅靠张量大小推断。奇数网格长度应先确认池化和恢复约定。

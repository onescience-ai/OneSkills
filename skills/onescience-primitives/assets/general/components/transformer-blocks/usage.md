# launch

窗口、物理切片和地球网格块由不同骨干实例化。启动前检查 token 网格、窗口分块、坐标或切片数以及 mask 的来源。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.transformer.SwinTransformerBlock import SwinTransformerBlock
from onescience.modules.transformer.Transolver_block import Transolver_block
from onescience.modules.transformer.earthtransformer3Dblock import EarthTransformer3DBlock

print("onescience.modules.transformer.SwinTransformerBlock.SwinTransformerBlock", inspect.signature(SwinTransformerBlock))
print("onescience.modules.transformer.SwinTransformerBlock.SwinTransformerBlock.forward", inspect.signature(SwinTransformerBlock.forward))
print("onescience.modules.transformer.Transolver_block.Transolver_block", inspect.signature(Transolver_block))
print("onescience.modules.transformer.Transolver_block.Transolver_block.forward", inspect.signature(Transolver_block.forward))
print("onescience.modules.transformer.earthtransformer3Dblock.EarthTransformer3DBlock", inspect.signature(EarthTransformer3DBlock))
print("onescience.modules.transformer.earthtransformer3Dblock.EarthTransformer3DBlock.forward", inspect.signature(EarthTransformer3DBlock.forward))
PY
```

# input_schema

SwinTransformerBlock 需要窗口布局，Transolver_block 使用物理 token 和切片设置，EarthTransformer3DBlock 使用压力层与三维网格组织。

# runtime_interfaces

各块由对应骨干构造并接收 token。窗口、分布式和物理注意力实现返回匹配其下游的更新表征。

- `modules.transformer.SwinTransformerBlock.SwinTransformerBlock` 的调用边界为 `forward(self, x)`。`src/onescience/modules/transformer/SwinTransformerBlock.py:23`
- `modules.transformer.Transolver_block.Transolver_block` 的调用边界为 `forward(self, fx)`。`src/onescience/modules/transformer/Transolver_block.py:12`
- `modules.transformer.earthtransformer3Dblock.EarthTransformer3DBlock` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/transformer/earthtransformer3Dblock.py:8`

# main_functions

进行窗口分割、注意力或物理切片，再把更新结果恢复到原 token 组织。

# execution_resources

依赖 PyTorch 与具体注意力、通信后端。内存随窗口大小、token 数、头数和分片布局变化。

# operation_limits

窗口必须与填充、mask 及恢复布局一起更换。分布式块还要确定同一通信组和切分轴。

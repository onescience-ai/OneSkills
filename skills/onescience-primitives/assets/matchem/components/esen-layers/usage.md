# launch

由 eSEN 骨干构造局部块并接入图。构造和调用前校对 SO(3) 表示、边方向及所用径向和空间配置。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.esen.esen_block import eSEN_Block
from onescience.modules.layer.esen.esen_block import Edgewise
from onescience.modules.layer.esen.esen_block import SpectralAtomwise

print("onescience.modules.layer.esen.esen_block.eSEN_Block", inspect.signature(eSEN_Block))
print("onescience.modules.layer.esen.esen_block.eSEN_Block.forward", inspect.signature(eSEN_Block.forward))
print("onescience.modules.layer.esen.esen_block.Edgewise", inspect.signature(Edgewise))
print("onescience.modules.layer.esen.esen_block.Edgewise.forward", inspect.signature(Edgewise.forward))
print("onescience.modules.layer.esen.esen_block.SpectralAtomwise", inspect.signature(SpectralAtomwise))
print("onescience.modules.layer.esen.esen_block.SpectralAtomwise.forward", inspect.signature(SpectralAtomwise.forward))
PY
```

# input_schema

eSEN_Block 接收骨干准备的分阶表示、相对边几何和相应径向数据。原子、边和方位轴沿用同一构图。

# runtime_interfaces

Edgewise 处理邻边，SpectralAtomwise 等按原子表征更新。eSEN_Block 由骨干消费并返回相应等变特征。

- `modules.layer.esen.esen_block.eSEN_Block` 的调用边界为 `forward(self, x, x_edge, edge_distance, edge_index, wigner, wigner_inv, node_offset: int=0)`。`src/onescience/modules/layer/esen/esen_block.py:210`
- `modules.layer.esen.esen_block.Edgewise` 的调用边界为 `forward(self, x, x_edge, edge_distance, edge_index, wigner, wigner_inv, node_offset: int=0)`。`src/onescience/modules/layer/esen/esen_block.py:22`
- `modules.layer.esen.esen_block.SpectralAtomwise` 的调用边界为 `forward(self, x)`。`src/onescience/modules/layer/esen/esen_block.py:135`

# main_functions

边侧先按旋转和径向基组织，再更新局部消息和原子侧特征。

# execution_resources

依赖配套 PyTorch、等变运算库及 eSEN 表示配置。旋转阶数、边数和径向宽度决定主要工作量。

# operation_limits

核对 SO(3) 约定、分阶布局及数据依赖。读出需用同一骨干配置，原子输入平移或旋转时按各阶预期比较结果。

# launch

分布式 Pangu 构造阶段块前需初始化它所用的并行配置。token 布局保留地表、压力层与窗口方向，不能按相同形状推断对应语义。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.fuser.pangudistributedfuser import PanguDistributedFuser
from onescience.modules.transformer.earthdistributedtransformer3Dblock import EarthDistributedTransformer3DBlock
from onescience.modules.func_utils.pangu_utils import DistributedMlp

print("onescience.modules.fuser.pangudistributedfuser.PanguDistributedFuser", inspect.signature(PanguDistributedFuser))
print("onescience.modules.fuser.pangudistributedfuser.PanguDistributedFuser.forward", inspect.signature(PanguDistributedFuser.forward))
print("onescience.modules.transformer.earthdistributedtransformer3Dblock.EarthDistributedTransformer3DBlock", inspect.signature(EarthDistributedTransformer3DBlock))
print("onescience.modules.transformer.earthdistributedtransformer3Dblock.EarthDistributedTransformer3DBlock.forward", inspect.signature(EarthDistributedTransformer3DBlock.forward))
print("onescience.modules.func_utils.pangu_utils.DistributedMlp", inspect.signature(DistributedMlp))
print("onescience.modules.func_utils.pangu_utils.DistributedMlp.forward", inspect.signature(DistributedMlp.forward))
PY
```

# input_schema

使用与 Pangu 源模型一致的地表、高空压力层、窗口和 token 均分配置。分布式 fuser/transformer 接收运行中的并行上下文。

# runtime_interfaces

PanguDistributedFuser 与 EarthDistributedTransformer3DBlock 在各阶段更新指定分片；DistributedMlp 消费保持相同布局的特征。

- `modules.fuser.pangudistributedfuser.PanguDistributedFuser` 的调用边界为 `forward(self, x)`。`src/onescience/modules/fuser/pangudistributedfuser.py:8`
- `modules.transformer.earthdistributedtransformer3Dblock.EarthDistributedTransformer3DBlock` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/transformer/earthdistributedtransformer3Dblock.py:12`
- `modules.func_utils.pangu_utils.DistributedMlp` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/func_utils/pangu_utils.py:8`

# main_functions

组件处理窗口划分、带偏置的交互和特征映射，将结果交给同一分布式 Pangu 设计的下游。

# execution_resources

需要 PyTorch、分布式配置及对应后端。记录每层特征切分、rank 和阶段通信，运行前确认所选并行构建有相应依赖。

# operation_limits

相同 tensor shape 不能说明阶段可互换。恢复时核对变量、压力层、patch 和窗口顺序以及实际分组。

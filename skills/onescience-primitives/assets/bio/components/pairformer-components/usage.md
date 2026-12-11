# launch

上层主干为 Pairformer 提供单体与成对表征以及相关掩码。两个版本的类名相同，检查导入路径及返回契约再读取结果。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.pairformer.onepairformer import OnePairformer
from onescience.modules.pairformer.boltzpairformer import PairformerModule as PairformerModule_2
from onescience.modules.block.boltztrunk import PairformerModule as PairformerModule_3

print("onescience.modules.pairformer.onepairformer.OnePairformer", inspect.signature(OnePairformer))
print("onescience.modules.pairformer.onepairformer.OnePairformer.forward", inspect.signature(OnePairformer.forward))
print("onescience.modules.pairformer.boltzpairformer.PairformerModule", inspect.signature(PairformerModule_2))
print("onescience.modules.pairformer.boltzpairformer.PairformerModule.forward", inspect.signature(PairformerModule_2.forward))
print("onescience.modules.block.boltztrunk.PairformerModule", inspect.signature(PairformerModule_3))
print("onescience.modules.block.boltztrunk.PairformerModule.forward", inspect.signature(PairformerModule_3.forward))
PY
```

# input_schema

上游给出长度 T 的单体表示和 T×T 的成对表示。单 token mask 与 pair mask 在两条轴上配套。

# runtime_interfaces

OnePairformer 调用注册实现。Boltz v1/v2 的 PairformerModule 由所属主干构造并读取各版本的输出契约。

- `modules.pairformer.onepairformer.OnePairformer` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/pairformer/onepairformer.py:17`
- `modules.pairformer.boltzpairformer.PairformerModule` 的调用边界为 `forward(self, s: Tensor, z: Tensor, mask: Tensor, pair_mask: Tensor, use_kernels: bool=False)`。`src/onescience/modules/pairformer/boltzpairformer.py:116`
- `modules.block.boltztrunk.PairformerModule` 的调用边界为 `forward(self, s: Tensor, z: Tensor, mask: Tensor, pair_mask: Tensor, chunk_size_tri_attn: Optional[int]=None, use_kernels: bool=False)`。`src/onescience/modules/block/boltztrunk.py:424`

# main_functions

各层更新单体与成对条目；与 masks 绑定的有效位置应在下游解释时保留。

# execution_resources

依赖 PyTorch 和所选实现的包配置。成对表示随 token 数平方增长，相关并行或扩展依赖按版本满足。

# operation_limits

同名类型应连同导入模块引用。不同版本的掩码规则、返回元组和头宽度不能互换。

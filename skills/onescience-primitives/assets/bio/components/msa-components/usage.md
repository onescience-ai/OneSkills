# launch

MSA 由对应模型的主干构造。用各版签名和结果定义区分比对行、token 列、掩码与 pair 更新字段。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.msa.onemsa import OneMSA
from onescience.modules.block.boltztrunk import MSAModule as MSAModule_2
from onescience.modules.block.boltztrunkv2 import MSAModule as MSAModule_3

print("onescience.modules.msa.onemsa.OneMSA", inspect.signature(OneMSA))
print("onescience.modules.msa.onemsa.OneMSA.forward", inspect.signature(OneMSA.forward))
print("onescience.modules.block.boltztrunk.MSAModule", inspect.signature(MSAModule_2))
print("onescience.modules.block.boltztrunk.MSAModule.forward", inspect.signature(MSAModule_2.forward))
print("onescience.modules.block.boltztrunkv2.MSAModule", inspect.signature(MSAModule_3))
print("onescience.modules.block.boltztrunkv2.MSAModule.forward", inspect.signature(MSAModule_3.forward))
PY
```

# input_schema

父模型提供比对表征、按 token 列对齐的单体和成对表示以及有效行列掩码。两个版本的字段从调用链识别。

# runtime_interfaces

OneMSA 透传给注册分支。各版本的 MSAModule 返回供配对主干消费的更新项。

- `modules.msa.onemsa.OneMSA` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/msa/onemsa.py:9`
- `modules.block.boltztrunk.MSAModule` 的调用边界为 `forward(self, z: Tensor, emb: Tensor, feats: dict[str, Tensor], use_kernels: bool=False)`。`src/onescience/modules/block/boltztrunk.py:116`
- `modules.block.boltztrunkv2.MSAModule` 的调用边界为 `forward(self, z: Tensor, emb: Tensor, feats: dict[str, Tensor], use_kernels: bool=False)`。`src/onescience/modules/block/boltztrunkv2.py:512`

# main_functions

比对列和行按各版本定义组织，配对上下文与 MSA 表征的交互输出交给父模型解释。

# execution_resources

需要匹配的 PyTorch 与对应版本依赖，部分路线还要求 fairscale。内存随比对深度、token 及成对轴增长。

# operation_limits

保留 token 对应和有效位。模型版本不同导致输出更新项及掩码语义变化，应从原输入逐项复核。

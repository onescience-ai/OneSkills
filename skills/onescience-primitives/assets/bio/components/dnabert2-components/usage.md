# launch

在既有 DNABERT-2 表征分析中，注意力检查输入的 Q/K/V 布局，池化检查 token mask。两者与同一编码器及词表版本配套。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.attention.dnabert2attention import torch_qkvpacked_attention
from onescience.modules.pooling.dnabert2pooling import pool_hidden_states

print("onescience.modules.attention.dnabert2attention.torch_qkvpacked_attention", inspect.signature(torch_qkvpacked_attention))
print("onescience.modules.pooling.dnabert2pooling.pool_hidden_states", inspect.signature(pool_hidden_states))
PY
```

# input_schema

以配套编码器产生的 Q/K/V 或隐状态为输入。pool_hidden_states 的掩码与 token 轴一致，padding 的定义跟词表及预处理配套。

# runtime_interfaces

torch_qkvpacked_attention 负责打包输入的注意力调用，池化接口按目标选择有效 token 的序列级表示。

- `modules.attention.dnabert2attention.torch_qkvpacked_attention` 的调用边界为 `torch_qkvpacked_attention(qkv: torch.Tensor, bias: torch.Tensor | None=None, causal: bool=False, softmax_scale: float | None=None)`。`src/onescience/modules/attention/dnabert2attention.py:8`
- `modules.pooling.dnabert2pooling.pool_hidden_states` 的调用边界为 `pool_hidden_states(hidden_states: torch.Tensor, attention_mask: torch.Tensor, mode: Literal['mean', 'max', 'cls']='mean')`。`src/onescience/modules/pooling/dnabert2pooling.py:8`

# main_functions

注意力聚合序列上下文。池化按所选策略从 token 表征得到每条序列的向量。

# execution_resources

需要 PyTorch 与配套编码器版本。注意力路径的设备和后端影响支持的 dtype 与序列长度；池化检查可用小表征。

# operation_limits

报告是否包含特殊位置和 padding。比较不同方法时固定词表、模型版本及输出层，按实际 mask 对齐。

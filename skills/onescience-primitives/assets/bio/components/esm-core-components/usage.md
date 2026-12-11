# launch

由具体 ESM 版本提供词表、token 排列及注意力统计。ContactPredictionHead 接收对齐的序列和注意力，归一化层按保留的轴配置。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.esm.layer_norm import ESM1LayerNorm
from onescience.modules.esm.heads import ContactPredictionHead

print("onescience.modules.esm.layer_norm.ESM1LayerNorm", inspect.signature(ESM1LayerNorm))
print("onescience.modules.esm.layer_norm.ESM1LayerNorm.forward", inspect.signature(ESM1LayerNorm.forward))
print("onescience.modules.esm.heads.ContactPredictionHead", inspect.signature(ContactPredictionHead))
print("onescience.modules.esm.heads.ContactPredictionHead.forward", inspect.signature(ContactPredictionHead.forward))
PY
```

# input_schema

内部层使用 ESM 模型版本对应的 token 和有效位。ContactPredictionHead 需要与 token 位置对齐的注意力统计。

# runtime_interfaces

ESM1LayerNorm 对指定维度归一化，接触预测头消费 tokens 和 attentions 并输出接触估计。

- `modules.esm.layer_norm.ESM1LayerNorm` 的调用边界为 `forward(self, x)`。`src/onescience/modules/esm/layer_norm.py:10`
- `modules.esm.heads.ContactPredictionHead` 的调用边界为 `forward(self, tokens, attentions)`。`src/onescience/modules/esm/heads.py:34`

# main_functions

注意力统计及位置掩码决定可解释项，接触读出处置相关的头维和成对序列轴。

# execution_resources

依赖 PyTorch 与匹配 ESM 版本和词表。读取注意力时内存随层、头数和序列长度的平方增长。

# operation_limits

核对特殊 token 与 padding 是否应从结果去除。接触估计的两条序列轴按模型定义对齐，不能直接映射到无对应关系的数据。

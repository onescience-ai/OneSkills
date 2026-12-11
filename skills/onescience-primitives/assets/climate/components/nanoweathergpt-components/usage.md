# launch

由 NanoWeatherGPT 的配置构造注意力与 Transformer block。token embedding 宽度、头数和上下文上限必须匹配，先在小序列校验因果轴。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.func_utils.nanoweathergpt_utils import GPTConfig
from onescience.modules.attention.nanoweathergptattention import NanoWeatherGPTAttention
from onescience.modules.transformer.nanoweathergptblock import NanoWeatherGPTBlock

print("onescience.modules.func_utils.nanoweathergpt_utils.GPTConfig", inspect.signature(GPTConfig))
print("onescience.modules.attention.nanoweathergptattention.NanoWeatherGPTAttention", inspect.signature(NanoWeatherGPTAttention))
print("onescience.modules.attention.nanoweathergptattention.NanoWeatherGPTAttention.forward", inspect.signature(NanoWeatherGPTAttention.forward))
print("onescience.modules.transformer.nanoweathergptblock.NanoWeatherGPTBlock", inspect.signature(NanoWeatherGPTBlock))
print("onescience.modules.transformer.nanoweathergptblock.NanoWeatherGPTBlock.forward", inspect.signature(NanoWeatherGPTBlock.forward))
PY
```

# input_schema

GPTConfig 定义 n_embd、头、上下文及 dropout。attention 和 block 读取 (B,T,n_embd) 的 token 表征。

# runtime_interfaces

NanoWeatherGPTAttention 和 NanoWeatherGPTBlock 由模型构造，更新 token 特征；词表投影由顶层模型执行。

- `modules.func_utils.nanoweathergpt_utils.GPTConfig` 的对象定义。`src/onescience/modules/func_utils/nanoweathergpt_utils.py:16`
- `modules.attention.nanoweathergptattention.NanoWeatherGPTAttention` 的调用边界为 `forward(self, x)`。`src/onescience/modules/attention/nanoweathergptattention.py:19`
- `modules.transformer.nanoweathergptblock.NanoWeatherGPTBlock` 的调用边界为 `forward(self, x)`。`src/onescience/modules/transformer/nanoweathergptblock.py:18`

# main_functions

因果注意力约束有效历史，MLP 通常将特征先扩到 4×n_embd 再投回原宽度。

# execution_resources

需要 PyTorch 与对应注意力后端。上下文 T、嵌入和头数影响内存，先用短序列检查形状。

# operation_limits

n_embd 和头数必须匹配。该组件接收嵌入而非原始天气场或整数 token，后者由模型顶部处理。

# launch

NanoWeatherGPT 以 (B,T) 的整数 token 启动。带目标时计算损失，自回归入口按相同词表生成；反量化和天气网格恢复在配套数据流程完成。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.nanoweathergpt.nanoweathergpt import NanoWeatherGPT
from onescience.modules.transformer.nanoweathergptblock import NanoWeatherGPTBlock

print("onescience.models.nanoweathergpt.nanoweathergpt.NanoWeatherGPT", inspect.signature(NanoWeatherGPT))
print("onescience.models.nanoweathergpt.nanoweathergpt.NanoWeatherGPT.forward", inspect.signature(NanoWeatherGPT.forward))
print("onescience.models.nanoweathergpt.nanoweathergpt.NanoWeatherGPT.generate", inspect.signature(NanoWeatherGPT.generate))
print("onescience.modules.transformer.nanoweathergptblock.NanoWeatherGPTBlock", inspect.signature(NanoWeatherGPTBlock))
print("onescience.modules.transformer.nanoweathergptblock.NanoWeatherGPTBlock.forward", inspect.signature(NanoWeatherGPTBlock.forward))
PY
```

同目录 README 给出检查点和数据准备。运行前核对数据编码及上下文配置。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/nanoweathergpt
python inference.py
```

# input_schema

idx 与可选 targets 都是 (B,T) 的整数 token，T 不超过 config.block_size。词表和天气离散化参数与权重配套。

# runtime_interfaces

forward 返回 (logits, loss)，无 targets 时 loss 为 None。generate 返回带续接 token 的索引序列，反量化由示例数据流程执行。

- `models.nanoweathergpt.nanoweathergpt.NanoWeatherGPT` 的调用边界为 `forward(self, idx, targets=None)`，`generate(self, idx, max_new_tokens, temperature=0.8, top_k=40)`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:39`
- `modules.transformer.nanoweathergptblock.NanoWeatherGPTBlock` 的调用边界为 `forward(self, x)`。`src/onescience/modules/transformer/nanoweathergptblock.py:18`

# main_functions

token 和位置嵌入进入因果 Transformer，输出在词表轴读出。generate 逐步按上下文预测下一 token。

# execution_resources

PyTorch CPU 可做小 token 张量检查。实际推理还需要检查点以及与训练一致的量化、反量化和网格配置。

# operation_limits

生成 token 数和物理预报步数由数据编排关系决定。改变词表或上下文会改变嵌入尺寸及 checkpoint 对应关系。

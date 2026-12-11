# launch

由 Stormer 连接气象变量嵌入、时效嵌入、Transformer block 及恢复端。变量标识与时间单位来自上游的批契约。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.embedding.stormerembedding import StormerWeatherEmbedding
from onescience.modules.embedding.stormertimestepembedder import StormerTimestepEmbedder
from onescience.modules.transformer.stormerblock import StormerBlock
from onescience.modules.head.stormerhead import StormerFinalLayer

print("onescience.modules.embedding.stormerembedding.StormerWeatherEmbedding", inspect.signature(StormerWeatherEmbedding))
print("onescience.modules.embedding.stormerembedding.StormerWeatherEmbedding.forward", inspect.signature(StormerWeatherEmbedding.forward))
print("onescience.modules.embedding.stormertimestepembedder.StormerTimestepEmbedder", inspect.signature(StormerTimestepEmbedder))
print("onescience.modules.embedding.stormertimestepembedder.StormerTimestepEmbedder.forward", inspect.signature(StormerTimestepEmbedder.forward))
print("onescience.modules.transformer.stormerblock.StormerBlock", inspect.signature(StormerBlock))
print("onescience.modules.transformer.stormerblock.StormerBlock.forward", inspect.signature(StormerBlock.forward))
print("onescience.modules.head.stormerhead.StormerFinalLayer", inspect.signature(StormerFinalLayer))
print("onescience.modules.head.stormerhead.StormerFinalLayer.forward", inspect.signature(StormerFinalLayer.forward))
PY
```

# input_schema

StormerWeatherEmbedding 的批数据包含与通道对应的变量标识。时效表示读取 time interval，token 网格与模型 patch 对齐。

# runtime_interfaces

变量嵌入和时效嵌入由 Stormer 组合，StormerBlock 返回更新后的 token，StormerFinalLayer 负责输出端投影。

- `modules.embedding.stormerembedding.StormerWeatherEmbedding` 的调用边界为 `forward(self, x: torch.Tensor, variables)`。`src/onescience/modules/embedding/stormerembedding.py:48`
- `modules.embedding.stormertimestepembedder.StormerTimestepEmbedder` 的调用边界为 `forward(self, t)`。`src/onescience/modules/embedding/stormertimestepembedder.py:11`
- `modules.transformer.stormerblock.StormerBlock` 的调用边界为 `forward(self, x, c)`。`src/onescience/modules/transformer/stormerblock.py:12`
- `modules.head.stormerhead.StormerFinalLayer` 的调用边界为 `forward(self, x, c)`。`src/onescience/modules/head/stormerhead.py:12`

# main_functions

通过变量编码和时间条件将时效信息注入块，然后用对应恢复路径重建气象网格。

# execution_resources

需要 PyTorch 和模型依赖。资源随变量数、patch token 和 block 深度增长，小样本可比较不同时效的形状。

# operation_limits

时间单位和变量通道必须与训练数据一致。更换输入通道后注意输出的变量映射与头配置。

# launch

按输入变量选择时间编码、空间编码或掩码层。上游先确定时间单位、坐标布局、token 顺序与有效位置规则。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.embedding.calendar_time_encoding import CalendarTimeEncoding
from onescience.modules.embedding.fourier_pos_embedding import FourierPosEmbedding
from onescience.modules.embedding.random_masking import RandomTokenMasking
from onescience.modules.embedding.oneembedding import OneEmbedding

print("onescience.modules.embedding.calendar_time_encoding.CalendarTimeEncoding", inspect.signature(CalendarTimeEncoding))
print("onescience.modules.embedding.calendar_time_encoding.CalendarTimeEncoding.forward", inspect.signature(CalendarTimeEncoding.forward))
print("onescience.modules.embedding.fourier_pos_embedding.FourierPosEmbedding", inspect.signature(FourierPosEmbedding))
print("onescience.modules.embedding.fourier_pos_embedding.FourierPosEmbedding.forward", inspect.signature(FourierPosEmbedding.forward))
print("onescience.modules.embedding.random_masking.RandomTokenMasking", inspect.signature(RandomTokenMasking))
print("onescience.modules.embedding.random_masking.RandomTokenMasking.forward", inspect.signature(RandomTokenMasking.forward))
print("onescience.modules.embedding.oneembedding.OneEmbedding", inspect.signature(OneEmbedding))
print("onescience.modules.embedding.oneembedding.OneEmbedding.forward", inspect.signature(OneEmbedding.forward))
PY
```

# input_schema

CalendarTimeEncoding 按输入时间字段和 periods/offsets/harmonics 配置，FourierPosEmbedding 接收坐标表征，RandomTokenMasking 使用模型 token 布局。

# runtime_interfaces

通过具体类或 OneEmbedding(style, **kwargs) 接入相应风格。返回可能包含嵌入、随机掩码或相关索引，按具体对象解包。

- `modules.embedding.calendar_time_encoding.CalendarTimeEncoding` 的调用边界为 `forward(self, fields)`。`src/onescience/modules/embedding/calendar_time_encoding.py:16`
- `modules.embedding.fourier_pos_embedding.FourierPosEmbedding` 的调用边界为 `forward(self, mesh_pos, clusters, cluster_mask)`。`src/onescience/modules/embedding/fourier_pos_embedding.py:4`
- `modules.embedding.random_masking.RandomTokenMasking` 的调用边界为 `forward(self, tokens: Tensor, mask_ratio=None, *, generator=None)`。`src/onescience/modules/embedding/random_masking.py:9`
- `modules.embedding.oneembedding.OneEmbedding` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/embedding/oneembedding.py:64`

# main_functions

时间编码展开周期相位，坐标编码构造频率特征，随机掩码在 token 轴选择有效位置。

# execution_resources

需要 PyTorch 和对应模型的变量/位置配置。随机掩码测试记录种子，时间编码明确原始字段的单位和取值范围。

# operation_limits

周期与单位不同会改变嵌入相位。不同 style 参数不互通，读取掩码时检查 True 表示保留还是屏蔽。

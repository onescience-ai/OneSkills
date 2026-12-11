# launch

KNO 的编码器将物理场送入潜空间，谱层更新模态，解码器恢复原场。网格维数、可用模态和历史通道在构造前配套固定。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.koopman.encoding import EncoderMLP
from onescience.modules.koopman.encoding import DecoderMLP
from onescience.modules.koopman.spectral import KoopmanOperator1D
from onescience.modules.koopman.spectral import KoopmanOperator2D

print("onescience.modules.koopman.encoding.EncoderMLP", inspect.signature(EncoderMLP))
print("onescience.modules.koopman.encoding.EncoderMLP.forward", inspect.signature(EncoderMLP.forward))
print("onescience.modules.koopman.encoding.DecoderMLP", inspect.signature(DecoderMLP))
print("onescience.modules.koopman.encoding.DecoderMLP.forward", inspect.signature(DecoderMLP.forward))
print("onescience.modules.koopman.spectral.KoopmanOperator1D", inspect.signature(KoopmanOperator1D))
print("onescience.modules.koopman.spectral.KoopmanOperator1D.forward", inspect.signature(KoopmanOperator1D.forward))
print("onescience.modules.koopman.spectral.KoopmanOperator2D", inspect.signature(KoopmanOperator2D))
print("onescience.modules.koopman.spectral.KoopmanOperator2D.forward", inspect.signature(KoopmanOperator2D.forward))
PY
```

# input_schema

编码器输入按构造的网格维数和变量宽度提供。KoopmanOperator1D/2D 作用于对应潜在场，并使用构造的模态数。

# runtime_interfaces

EncoderMLP/EncoderConv 各自建立潜在表示；KoopmanOperator.forward 在谱空间传播；对应解码器恢复可比较的物理量。

- `modules.koopman.encoding.EncoderMLP` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/koopman/encoding.py:15`
- `modules.koopman.encoding.DecoderMLP` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/koopman/encoding.py:27`
- `modules.koopman.spectral.KoopmanOperator1D` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/koopman/spectral.py:7`
- `modules.koopman.spectral.KoopmanOperator2D` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/koopman/spectral.py:46`

# main_functions

编码、潜空间模态更新与解码分属不同对象。保存原网格与潜在布局便于解释恢复结果。

# execution_resources

PyTorch FFT 即可验证小网格。模态数和隐通道影响谱权重与中间表示。用合成低频场先找出频带边界。

# operation_limits

更换维数或网格分辨率后复核频带可用性。重建误差和多步潜在演化误差应分别检查。

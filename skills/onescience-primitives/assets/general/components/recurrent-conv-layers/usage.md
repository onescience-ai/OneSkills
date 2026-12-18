# launch

```python
import torch
from pathlib import Path
from runpy import run_path


source = Path.home() / "onescience/src/onescience/modules/layer/rnn/layers.py"
_ConvGRULayer = run_path(str(source))["_ConvGRULayer"]
cell = _ConvGRULayer(3, 8, 2)
x = torch.randn(2, 3, 15, 17)
h = x.new_zeros(2, 8, 15, 17)
h_next = cell(x, h)
assert h_next.shape == h.shape
```

验证第二步对历史状态的依赖，并单独检查样本重置：

```python
with torch.no_grad():
    continued = cell(x, h_next)
    restarted = cell(x, torch.zeros_like(h))
    torch.testing.assert_close(restarted, h_next)
    assert continued.shape == h.shape and torch.isfinite(continued).all()
```

# input_schema

将视频或场序列先分解为单步输入。用 x.new_zeros 初始化同设备状态。

批内轨迹长度不一时为每条轨迹保存有效步标志。结束后将对应状态切片清零，或仅选取仍活跃的样本；只交换 x 的批顺序会把历史分配给错误样本。

# runtime_interfaces

`cell(x, hidden)` 不会自动缓存状态。下一步显式传回 h_next；独立样本切换时重置。

处理完整序列可按 frames.unbind(dim=1) 循环，将 cell 的返回值传给下一帧。如需每步结果再 stack 到时间轴；只需末态时不必收集列表。

# main_functions

`_get_same_padding` 逐轴计算补边；GRU 的更新门越接近 1，保留旧隐状态的比例越高。

若输出几乎复制旧值，检查更新门是否接近 1；若状态增长过快，检查候选激活和输入尺度。两门均在首个卷积后按通道切分，顺序为 reset、update。

# execution_resources

每步保存空间状态和门值。训练时按反传窗口管理计算图，推理时禁用梯度。

对 B=2、隐宽 8、15×17 的 float32 单元，仅一个状态就需 16,320 字节。跨步保留梯度还会保存卷积与门的中间量；detach 会截断梯度而不会清零数值。

# operation_limits

正常导入路径为 `onescience.modules.layer.rnn.layers`。当前源码树的 rnn_seq2seq.py 和 rnn_one2many.py 仍引用缺失的 `onescience.models.layers.get_activation`，可能在包初始化时失败。上面的独立测试仅验证 layers.py，不表示整个 RNN 包可导入。

示例验证单步，不覆盖长序列稳定性。转置层和残差块还应分别用奇偶尺寸核对边界。

捷径相加报尺寸不匹配时，先列出每个轴的主路 ceil(L/2) 与池化路 floor(L/2)。如需补到偶数，在上游记录补边位置，解码后按记录裁回。

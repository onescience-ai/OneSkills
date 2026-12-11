# launch

CorrDiff 的 mean、denoise、sample 共用 coarse 的通道优先布局。下方随机张量检查均值与采样的输出网格。完整推理使用仓库示例中的归一化数据与模型权重。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.corrdiff.corrdiff import CorrDiff
from onescience.models.corrdiff.corrdiff import RegressionUNet

print("onescience.models.corrdiff.corrdiff.CorrDiff", inspect.signature(CorrDiff))
print("onescience.models.corrdiff.corrdiff.CorrDiff.forward", inspect.signature(CorrDiff.forward))
print("onescience.models.corrdiff.corrdiff.RegressionUNet", inspect.signature(RegressionUNet))
print("onescience.models.corrdiff.corrdiff.RegressionUNet.forward", inspect.signature(RegressionUNet.forward))
PY
```

以下代码检查最小输入的输出形状或解析值。

```python
import torch
from onescience.models.corrdiff.corrdiff import CorrDiff

model = CorrDiff(
    in_channels=2, out_channels=1, base_channels=4, feature_size=8, output_size=16,
).eval()
coarse = torch.randn(1, 2, 4, 4)
with torch.no_grad():
    mean = model(coarse, mode="mean")
    sample = model(coarse, mode="sample", steps=2)
assert mean.shape == sample.shape == (1, 1, 16, 16)
```

脚本从配置读取数据与采样设定，可通过 --checkpoint 指定已有权重。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/CorrDiff
python inference.py --help
```

# input_schema

coarse 为 (B,in_channels,H_coarse,W_coarse)。mean 分支只读 coarse；denoise 还读与细网格 mean 同形的 noisy 残差及每样本正 sigma。

- 设 C_in 为粗场通道数、C_out 为目标通道数。condition 先把 coarse 对齐到 mean 的格点，再与 mean 拼接为 C_in+C_out 通道。ResidualDenoiser 再拼接 noisy，输入投影共 C_in+2*C_out 通道。

# runtime_interfaces

CorrDiff.forward 根据 mode 分派。mean 返回细网格均值，denoise 返回估计残差，sample 返回均值加残差。每次 sample 形成一个候选场，调用方构造集合轴。

| 调用 | 返回 | 用于校验 |
| --- | --- | --- |
| model(coarse, mode="mean") | 细网格背景场 | 单独验收决定性重建 |
| model(coarse, mode="denoise", mean=mean, noisy=noisy, sigma=sigma) | 去噪残差 | sigma 每个样本一个值，广播到 NCHW |
| model(coarse, mode="sample", steps=...) | 一个完整细网格场 | 多次调用后显式组织集合维 |

- `models.corrdiff.corrdiff.CorrDiff` 的调用边界为 `forward(self, coarse, mode='sample', mean=None, noisy=None, sigma=None, **sample_options)`。`src/onescience/models/corrdiff/corrdiff.py:79`
- `models.corrdiff.corrdiff.RegressionUNet` 的调用边界为 `forward(self, coarse)`。`src/onescience/models/corrdiff/corrdiff.py:28`

# main_functions

condition 把粗场插值到 mean 的格点后沿通道拼接。denoise 使用 sigma_data 进行 EDM 预条件。sample 按 Karras 调度更新残差，Heun 在末步之前执行校正。

# execution_resources

PyTorch 小例可在 CPU 验证。仓库脚本还需配置和检查点，输入的变量顺序、归一化与权重必须对应。计算量随细网格尺寸、采样步数和成员数增长。

- 仓库脚本 examples/earth/CorrDiff/inference.py 接收 --config 和 --checkpoint。launch 里的无权重示例只验证代码路径和尺寸。
- ConvBlock 将通道分为 min(8,out_channels) 组，改变 base_channels 时需同步检查各层 GroupNorm 整除条件。

# operation_limits

源码中 mode 为 mean 或 denoise 以外的值会落到 sample，调用方应先校验拼写。noisy、mean 的形状不同或 sigma 取零会破坏去噪，零终点由采样流程另行处理。

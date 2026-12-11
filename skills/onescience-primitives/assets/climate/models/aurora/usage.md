# launch

先用构建入口确定模型与权重。AuroraOneScience 接收通道固定的 ERA5 张量和 times，由适配器组装原生 Batch。递推调用可直接返回带步数轴的张量。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.aurora.aurora import build_aurora_model
from onescience.models.aurora.aurora import AuroraOneScience
from onescience.models.aurora.aurora_batch import Batch

print("onescience.models.aurora.aurora.build_aurora_model", inspect.signature(build_aurora_model))
print("onescience.models.aurora.aurora.AuroraOneScience", inspect.signature(AuroraOneScience))
print("onescience.models.aurora.aurora.AuroraOneScience.forward", inspect.signature(AuroraOneScience.forward))
print("onescience.models.aurora.aurora_batch.Batch", inspect.signature(Batch))
PY
```

实际推理用匹配的 ERA5 数据、静态场和检查点。命令行可配置预测步数、设备与样本上限。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/AURORA
python inference.py --help
```

# input_schema

AuroraOneScience 接收 (B,T,69,H,W)，T 为 1 或 2，69 个通道必须按 DEFAULT_ERA5_CHANNEL_ORDER 排列。times 指定各样本时刻，静态场 lsm、z、slt 均为 (H,W)。适配器将天气变量拆成 Batch 的 surf_vars 和 atmos_vars，并保存经纬度和气压层。

# runtime_interfaces

build_aurora_model(config) 返回 AuroraOneScience。forward(inputs, times=..., return_batch=False) 默认返回预测张量，开启 return_batch 后返回原生 Batch。rollout(inputs, times=..., steps=...) 返回 (B,steps,69,H_out,W_out)，steps 必须为正数。

- `models.aurora.aurora.build_aurora_model` 的调用边界为 `build_aurora_model(config: Mapping[str, object], *, project_root: str | Path | None=None, load_pretrained: bool=False)`。`src/onescience/models/aurora/aurora.py:408`
- `models.aurora.aurora.AuroraOneScience` 的调用边界为 `inputs`、`times`、`static_vars`、`lat`、`lon`、`return_batch`。`src/onescience/models/aurora/aurora.py:162`
- `models.aurora.aurora_batch.Batch` 的对象定义。`src/onescience/models/aurora/aurora_batch.py:72`

# main_functions

Perceiver 编码分组变量并交给 Swin 3D 主干，解码器恢复地表和高空变量。Batch 随预测携带坐标和时间元数据。

# execution_resources

实际脚本需要配套 ERA5 路径、静态 npz、变量配置和检查点。全分辨率内存受网格大小、气压层、batch 和递推长度影响。

# operation_limits

常驻静态场需匹配输入网格，坐标要求纬度递减、经度递增。若使用默认张量返回，通过起报时间和 rollout 步数追踪时效；若需要批元数据则开启 return_batch。做指标前检查输出网格是否因 patch 裁剪少一行纬度。

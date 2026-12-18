# launch


AFNONet 用于规则网格预测，PrecipNet 用于降水分支。构造时要一起确定网格尺寸、patch 大小和通道，再传入相同布局的场。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.afno.afnonet import AFNONet
from onescience.models.afno.afnonet import PrecipNet

print("onescience.models.afno.afnonet.AFNONet", inspect.signature(AFNONet))
print("onescience.models.afno.afnonet.AFNONet.forward", inspect.signature(AFNONet.forward))
print("onescience.models.afno.afnonet.PrecipNet", inspect.signature(PrecipNet))
print("onescience.models.afno.afnonet.PrecipNet.forward", inspect.signature(PrecipNet.forward))
PY
```

# input_schema

AFNONet 使用 (B,C,H,W)，H、W 必须与构造时 img_size 一致。实际使用 params.patch_size、params.N_in_channels、params.N_out_channels 和 params.num_blocks。签名中的同名尺寸默认值不能代替 params，宽度与分块数需可整除。

# runtime_interfaces

AFNONet.forward(x) 返回 (B,out_chans,H,W) 的场。PrecipNet.forward(x) 先调用给定 backbone，再经周期 padding、卷积和 ReLU 得到降水输出。backbone 的输出通道数要匹配 PrecipNet 的 params.N_out_channels。

- `models.afno.afnonet.AFNONet` 的调用边界为 `forward(self, x)`。`src/onescience/models/afno/afnonet.py:171`
- `models.afno.afnonet.PrecipNet` 的调用边界为 `forward(self, x)`。`src/onescience/models/afno/afnonet.py:152`

# main_functions

PatchEmbed 将规则网格降到 patch；AFNO2D 对每个通道块做频域混合；末端 head 和重排恢复空间分辨率。

# execution_resources

需要 PyTorch、einops 及导入链所用的 torchvision/timm。内存随 H/patch_H、W/patch_W 及嵌入宽度增长，完整天气网格和小样本形状验证分开设置。

# operation_limits

改变分辨率会改变固定位置表和 token 数。插入 AFNO2D 时要用通道末维的 patch 特征，模型顶层仍接受通道优先的场。

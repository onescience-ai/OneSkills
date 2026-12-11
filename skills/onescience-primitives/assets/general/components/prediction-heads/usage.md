# launch

预测头由主干输出宽度和目标分布构造。实际调用前确定高斯或 Bernoulli–Gamma 参数解释，U-Net 头则按目标栅格通道输出。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.head.bernoulli_gamma_head import BernoulliGammaHead
from onescience.modules.head.gaussian_head import GaussianOutputHead
from onescience.modules.head.unet_head import UNetHead2D

print("onescience.modules.head.bernoulli_gamma_head.BernoulliGammaHead", inspect.signature(BernoulliGammaHead))
print("onescience.modules.head.bernoulli_gamma_head.BernoulliGammaHead.forward", inspect.signature(BernoulliGammaHead.forward))
print("onescience.modules.head.gaussian_head.GaussianOutputHead", inspect.signature(GaussianOutputHead))
print("onescience.modules.head.gaussian_head.GaussianOutputHead.forward", inspect.signature(GaussianOutputHead.forward))
print("onescience.modules.head.unet_head.UNetHead2D", inspect.signature(UNetHead2D))
print("onescience.modules.head.unet_head.UNetHead2D.forward", inspect.signature(UNetHead2D.forward))
PY
```

二维高斯头沿通道投影，返回均值与正标准差。

```python
import torch
from onescience.modules.head.gaussian_head import GaussianOutputHead

head = GaussianOutputHead(8, 2, spatial_dims=2)
mean, scale = head(torch.randn(1, 8, 5, 7))
assert mean.shape == scale.shape == (1, 2, 5, 7)
assert (scale > 0).all().item()
```

# input_schema

GaussianOutputHead 在 spatial_dims=0 时用最后一维，在 1/2/3 时接收 (B,C,*space)。BernoulliGammaHead 和 UNetHead 各自组织分布通道或预测场。

- spatial_dims 取 0/1/2/3，空间模式要求输入 rank 等于 spatial_dims+2，通道轴宽度为 in_channels。

# runtime_interfaces

GaussianOutputHead.forward 返回同形 mean 与 scale；它们是均值和标准差。UNetHead 返回物理场分量，Bernoulli–Gamma 按接口拆解参数。

- `modules.head.bernoulli_gamma_head.BernoulliGammaHead` 的调用边界为 `forward(self, features: Tensor)`。`src/onescience/modules/head/bernoulli_gamma_head.py:21`
- `modules.head.gaussian_head.GaussianOutputHead` 的调用边界为 `forward(self, features)`。`src/onescience/modules/head/gaussian_head.py:16`
- `modules.head.unet_head.UNetHead2D` 的调用边界为 `forward(self, x)`。`src/onescience/modules/head/unet_head.py:35`

# main_functions

高斯头投影到两套通道后分开读出，scale 用 softplus 加正下界。分布头只参数化其支持的边缘量。

# execution_resources

需要 PyTorch。head 的空间维度、通道及 batch 决定输入内存。随机张量可用来核对正尺度及形状。

# operation_limits

最小尺度需有限且为正。标准差用于分布量核算，而输出场的有效范围要按任务头及上游数据约束评估。

- GaussianOutputHead 的 scale = softplus(raw_scale) + min_scale。联合不确定性依赖外部结构，独立边缘参数不足以表示变量间协方差。

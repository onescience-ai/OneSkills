# launch

训练直接构造 `onescience.models.gfno` 中的独立模型，由调用方组织损失和参数更新。`onescience.models.cfd_benchmark` 下的同名实现不共用此构造接口。

```python
import torch
from onescience.models.gfno import GFNO

axis = torch.linspace(0, 1, 32)
pos = torch.stack(torch.meshgrid(axis, axis, indexing="ij"), -1).reshape(1, 1024, 2)
fx = torch.randn(1, 1024, 3)
model = GFNO(in_dim=3, out_dim=2, spatial_shape=(32, 32), modes=6).eval()
with torch.no_grad():
    y = model(pos, fx)
assert y.shape == (1, 1024, 2) and torch.isfinite(y).all()
```

下面的检查对实际补齐尺寸做频带验收，避免把静默截断当作合法配置：

```python
h, w = (n + p for n, p in zip(model.spatial_shape, model.padding))
m, c = model.modes, h // 2
assert m >= 1 and 0 <= c-m+1 and c+m <= h and m <= w//2+1
assert model.group_size == (8 if model.reflection else 4)
```

# input_schema

示例把每点 3 个特征映射到 2 个场变量。检查 pos 与 fx 的点编号一致，不能只给未带批轴的坐标。

多样本共享网格时先 pos.expand(B,-1,-1)，再核对 fx.shape[:2]。不要直接传 [N,2]，入口第一行按三维解包。

# runtime_interfaces

`GFNO(in_dim, out_dim, spatial_shape, hidden_dim=64, modes=12, num_layers=4, space_dim=2, include_pos=True, activation='gelu', reflection=False, pad_to_multiple=16)`；`forward(pos, fx=None)`。

独立模型只读 pos 的批轴和点数来验证网格，真正的二维形状来自构造参数。传入乱序点云不会触发自动插值或排序。

# main_functions

`_pad` 和 `_unpad` 成对处理右下边界。GNorm 的 group_size 要与各层的 reflection 一致。不要把 Benchmark args 传给构造函数。

可给 p 和 q 注册前向钩子：p 的输出应为补齐空间与 D×G 通道，q 的输入空间已回到 H×W。前者不符查群大小，后者不符查裁边。

# execution_resources

在支持 FFT 的 PyTorch 后端先用 float32。记录补齐后的 H、W 和群大小；反射分支会扩大激活，显存不足先缩小 batch。

测量显存时固定 B、D 和补齐形状再改变 reflection。若显存尖峰来自完整频谱分配，只降低 modes 未必有效，因为逆变换前仍需创建整张半谱。

# operation_limits

频谱索引出错时先核对模式窗口是否落在实际频轴内。直接更改网格分辨率需要重建 spatial_shape 和补边信息。

检查错位时先对单点脉冲验证展平、补边、裁边的往返。周期问题不能假设补零等于周期延拓；比较关闭补边后的边界误差。

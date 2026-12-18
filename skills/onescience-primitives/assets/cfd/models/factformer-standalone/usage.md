# launch

训练直接构造 `onescience.models.factformer` 中的独立模型，由调用方组织损失和参数更新。`onescience.models.cfd_benchmark` 下的同名实现不共用此构造接口。

```python
import torch
from onescience.models.factformer import FactFormer2D

axis = torch.linspace(0, 1, 32)
pos = torch.stack(torch.meshgrid(axis, axis, indexing="ij"), -1).reshape(1, 1024, 2)
fx = torch.randn(1, 1024, 3)
model = FactFormer2D(in_dim=3, out_dim=2, spatial_shape=(32, 32)).eval()
with torch.no_grad():
    y = model(pos, fx, latent_steps=2)
assert y.shape == (1, 1024, 4) and torch.isfinite(y).all()
```

同一权重下验证前缀不随请求步数变化，并同时检查无批轴坐标的广播：

```python
with torch.no_grad():
    first = model(pos[0], fx, latent_steps=1)
    torch.testing.assert_close(first, y[..., :2])
    assert y.reshape(1, 32, 32, 2, 2).shape[-2:] == (2, 2)
```

# input_schema

示例用 3 个输入通道预测两个时刻、每步 2 个变量。将标签也按同一时序拼接；坐标和场共用设备、浮点精度与网格编号。

例中 fx 的 3 维只是接口测试，并不代表 3 帧双变量。真实历史窗口要先确认最后一轴是按时间还是按变量分组，并把该约定与归一化参数一起保存。

# runtime_interfaces

`FactFormer2D(in_dim, out_dim, spatial_shape, hidden_dim=128, depth=4, heads=8, mlp_ratio=2, dropout=0., activation='gelu', include_pos=True, space_dim=2, latent_multiplier=2., max_latent_steps=4)`；`forward(pos, fx, latent_steps=1)`。

共享坐标可以传 `[N,2]`；不同样本的网格若不一致，必须传各自的 `[B,N,2]`。即便 include_pos=False，forward 也会访问 pos 的维度，不能传 None。

# main_functions

`initialize_weights` 重置线性层及 LayerNorm，构造时已调用，恢复权重后不要再调用。`forward` 循环解码并 cat，外层无需重复编码。

定位非有限值时依次检查 preprocess、最后一个空间块、expand_latent 和各步 to_out。只有后几步发散时，比较每次 propagator 残差相对于输入的范数，区分空间编码误差与递推增幅。

# execution_resources

空间块开销由网格、宽度和深度决定；增加步数会保留更多解码结果与训练计算图。先在 eval 下比较一步和多步首切片。

解码输出至少占 `B*N*T*out_dim*元素字节数`。单步就超出预算时优先缩小批量或网格；同一批仅长预测超限，才考虑缩短展开步数或减少保留的中间状态。

# operation_limits

单次调用不跨批保存潜变量。超出时间表的长预测需要明确历史窗口滑动、归一化与反馈变量选择。

超出上限会触发 ValueError。把两次两步调用简单拼成四步不会延续前一调用的状态，第二次将重新使用时间表第 0 行。

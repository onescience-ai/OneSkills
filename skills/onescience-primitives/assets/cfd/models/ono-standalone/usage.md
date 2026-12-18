# launch

训练直接构造 `onescience.models.ono` 中的独立模型，由调用方组织损失和参数更新。`onescience.models.cfd_benchmark` 下的同名实现不共用此构造接口。

```python
import torch
from onescience.models.ono import ONO

axis = torch.linspace(0, 1, 32)
pos = torch.stack(torch.meshgrid(axis, axis, indexing="ij"), -1).reshape(1, 1024, 2)
fx = torch.randn(1, 1024, 3)
model = ONO(in_dim=3, out_dim=2, num_layers=2, psi_dim=8).train()  # 用合成数据检查训练分支的形状，不保存该批统计
with torch.no_grad():
    y = model(pos, fx)
assert y.shape == (1, 1024, 2) and torch.isfinite(y).all()
```

验证 eval 不修改缓冲区；这里只验证状态管理，不以合成数据估计精度：

```python
before = [b.feature_cov.clone() for b in model.blocks]
assert all(torch.isfinite(c).all() and c.abs().sum() > 0 for c in before)
model.eval()
with torch.no_grad():
    model(pos, fx)
for c, block in zip(before, model.blocks):
    torch.testing.assert_close(c, block.feature_cov, rtol=0, atol=0)
```

# input_schema

随机点特征仅做形状检查。真实评估重新加载含 feature_cov 的权重，执行 `model.eval()`，不要保留示例批次产生的统计。

以点数分桶可减少补齐；若存在无效点，仅对最终 loss 乘掩码仍无法消除这些点对二阶矩和注意力的影响。

# runtime_interfaces

`ONO(in_dim, out_dim, hidden_dim=64, num_layers=8, num_heads=8, space_dim=2, include_pos=True, dropout=0., activation='gelu', mlp_ratio=1, attn_type='nystrom', psi_dim=8)`；`forward(pos, fx=None)`。

用 model.named_buffers() 查找以 feature_cov 结束的键。保存 model.parameters() 或仅导出训练参数会漏掉它们；用完整 state_dict 严格重载。

# main_functions

`initialize_weights` 初始化线性和归一化层；`forward` 逐层传递 (x,z)。可逐层查看 `block.feature_cov` 的有限性与秩。

诊断时对每个缓存先检查 isfinite，再用 torch.linalg.eigvalsh 检查对称部分的极值。单层骤降通常应回看该层输入和投影，首层异常则先核对归一化。

# execution_resources

白化分解针对 psi_dim 阶方阵。先用 float32 排除低精度分解问题。`no_grad` 不会阻止训练模式的缓存更新。

采样点翻倍会增加基张量和场张量，但不改变每层 r×r 的缓冲大小。若内存瓶颈随 N 快速上升，应分别测量注意力与投影。

# operation_limits

没有显式点掩码参数；填充点会影响统计。Cholesky 失败时排查非有限值、重复点及投影秩。

不同训练批会改变白化变换；同一输入在 train 和 eval 的结果不要求逐点相同。确定性检查应在固定权重、固定缓冲、eval 下完成。

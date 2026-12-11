# description

SRResNet 以 3D 卷积、残差块和体素重排对低分辨率体场做空间超分辨率。

# when_to_use

针对低分辨率三维体场的空间放大。输入顺序保持通道优先，低分辨率和目标使用同一物理域。

# inputs

形状 (B,C,D,H,W) 的低分辨率体场。

`SRResNet.forward` 的形参包括 `in_vars`。`src/onescience/models/srrn/super_res_net.py:139`

# outputs

经过子体素重排的高分辨率体场。

`SRResNet.forward` 的源码返回分支包括 `output`。`src/onescience/models/srrn/super_res_net.py:139`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 核对各维放大倍数与监督网格，再在体场各轴上验证尺寸和边界误差。
3. 检查 D、H、W 各自符合倍率，再按体素坐标对齐误差与边界，防止轴交换造成表面正确的 shape。

# constraints

输入采用三维卷积布局。核对上采样倍数和高分辨率监督场的网格对齐。

- `SRResNet` 构造阶段条件 `scaling_factor not in {2, 4, 8}` 成立时抛出 `ValueError`。`src/onescience/models/srrn/super_res_net.py:32`

# next_phase_recommendation

改变放大倍率时检查子体素重排的通道整除条件，重新校对目标体网格。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`SRResNet.forward` 的形参包括 `in_vars`。`src/onescience/models/srrn/super_res_net.py:139`

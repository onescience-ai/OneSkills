# architecture_overview

GFNO 独立算子在二维规则网格上组合群等变谱卷积和局部残差路径，用于比较旋转与反射先验。

C4 对应 0、90、180、270 度四种旋转；D4 还包含反射。提升层把一个物理特征映射到多个方向响应，隐藏层在方向之间共享变换后的卷积核，输出层消去群轴。这里没有任意角度连续旋转的保证。

# parameter_scale

hidden_dim=64，modes=12，num_layers=4。群大小 G=4 或 8，隐藏场通道为 D×G；群共享权重，不能把激活数当参数数。统计时另记复数参数的存储量。

单个实空间隐藏场需要 B×D×G×H′×W′ 个标量。B=1、D=64、32×32、float32 时，C4 为 1 MiB、D4 为 2 MiB，尚未包括 FFT 临时量、梯度及优化器状态。

# architecture_structure

StandardMLP 后由 p 提升到群表示。每层执行 GNorm → GSpectralConv2d → GNorm → GroupEquivariantMLP2d，加上原输入的群卷积分支，除末层外再用 GELU。裁边后由 q 投回物理变量。

谱支路先 rfft2，仅在高轴 fftshift，将零频移到 c=H′//2。对切片 [c-m+1:c+m, :m] 的每个频点做复通道混合，其他位置置零，再逆移位并 irfft2。局部支路不受该频窗截断，因此输出并非严格带限。

# input_schema

`pos[B,H*W,space_dim]` 必传。`fx[B,H*W,in_dim]` 在 in_dim 非零时必传。include_pos 控制是否拼接坐标；纯坐标输入用 in_dim=0 且保留坐标。

点 n=i×W+j 必须对应同一行列的坐标和场。以 30×45 为例，pos 仍有 1350 个点，不要在调用前把标签也补到 32×48。若关掉坐标且 in_dim=0，空特征无法提供位置差异。

# output_schema

`[B,H*W,out_dim]`，按原网格顺序返回，补齐区域不参与最终点数。

对标量压力取 y[...,0].reshape(B,H,W) 即可。对速度需保存分量顺序、坐标正向和单位；比较旋转前后结果时，空间索引旋转与物理向量旋转缺一不可。

# shape_transformations

MLP 输出换轴为 `[B,D,H,W]`，右、下分别补到 pad_to_multiple 的倍数。GNorm 将 `[B,D*G,H',W']` 视作 `[B,D,G,H',W']` 做 InstanceNorm3d 后合并。末端先去补边再展平。

对于 30×45、补齐倍数 16，实际频谱是 32×25，m=6 时保留行 11 到 21、列 0 到 5。宽轴已经是实 FFT 的半谱，不能再对其做与高轴相同的居中切片。

# key_dependencies

PyTorch、modules.equivariant.group_conv.GroupEquivariantConv2d、modules.fourier.group_spectral.GSpectralConv2d、modules.mlp.GMLP 及 MLP。

GSpectralConv2d 通过 Hermitian 群卷积构造权重，使用 einsum 沿输入通道收缩；中间输出频谱显式分配为 torch.cfloat。切换双精度时应检查这一边界而非仅检查输入 dtype。

# common_modification_points

reflection=False 使用四个旋转元素；打开后增加反射。改变 modes 要匹配补齐后的频谱和权重尺寸。pad_to_multiple=1 禁止额外补边。

为完整保留频窗，要求 m≥1、c-m+1≥0、c+m≤H′、m≤W′//2+1。调 modes 改变核边长 2m−1；调补齐倍数则改变频率采样间距，即使权重能加载也要重评。

# implementation_risks

仅支持二维；层数和补齐倍数至少 1。补零、绝对坐标及边界条件都可能改变端到端等变性，不能仅从卷积类型推断误差为零。

越界时 Python 切片可能截短或从末尾计数，底层还会按实际切片大小裁权重。输出形状正确不代表使用了预期频带。右下单侧补齐也可能打破旋转对称。

# code_references

- `src/onescience/models/gfno/__init__.py`
- `src/onescience/models/gfno/gfno.py`

- `src/onescience/modules/fourier/group_spectral.py`：频谱窗口与逆变换。
- `src/onescience/modules/equivariant/group_conv.py`：群权重构造和方向变换。

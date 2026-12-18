# architecture_overview

FactFormer2D 在二维规则网格上分轴建模空间关系，复用一次空间编码，通过带时间嵌入的潜状态递推输出多步物理场。

空间编码只发生一次。与把上一步预测拼回历史窗口的自回归模型不同，第 2 步依赖第 1 步更新后的隐向量，不经过物理量解码和再编码。因而可以让输入和输出通道不相等；代价是接口没有中途注入新观测的参数。

# parameter_scale

默认 hidden_dim=128、depth=4、heads=8、mlp_ratio=2。潜宽 L=int(hidden_dim*latent_multiplier)，默认 256；可学习时间表有 max_latent_steps×L 个标量，默认 4×256。实际总量用 `sum(p.numel() for p in model.parameters())` 核对。

设隐藏宽 D、潜宽 L、最大步数 K。展开矩阵占 D×L，时间表占 K×L。将默认 K 从 4 改为 8 只新增 1024 个标量，增加实际请求的步数则不增加参数。与此相反，加深 depth 会增加独立空间块，不会延长可请求的时间范围。

# architecture_structure

StandardMLP 将输入经 2 倍隐藏宽度投影到 D。各 Factformer_block 固定 structured_2D、last_layer=False。无偏置线性层扩到 L；第 t 步先算 u=h+E[t]，再算 h=u+propagator(u)，共享 to_out 解码。下一步复用 h，不回填已解码的场。

块内先对归一化后的点特征恢复 H×W，沿另一空间轴汇聚后分别形成 H×H、W×W 权重，先沿高、再沿宽作用于值张量。合并头后经过残差和预归一化 MLP。以 32×32 为例，每头两张轴权重表共 2048 个元素，全点对表则需 1,048,576 个；这一对比只计算权重表，不是总显存或耗时比。

# input_schema

`fx[B,N,in_dim]` 必填；`pos[N,space_dim]` 或 `[1,N,space_dim]` 或 `[B,N,space_dim]` 可广播批轴。N=H×W，spatial_shape=(H,W)。include_pos=False 仍检查点和批维。历史时间与变量按上游约定展平。

例如连续 3 帧，每帧 (u,v)，按 `[u₋₂,v₋₂,u₋₁,v₋₁,u₀,v₀]` 编成 in_dim=6；开坐标时首层实际接收 8 维，不要再把坐标计入 in_dim。展平索引应为 `n=i*W+j`，可检查 `n=W` 是否正好落在第二行第一个点。

# output_schema

`[B,N,latent_steps*out_dim]`，最后一维先时间后变量；第 t 步切片 `[...,t*out_dim:(t+1)*out_dim]`。

两步双变量的结果是 `[u₁,v₁,u₂,v₂]`。若标签原为 `[B,T,H,W,C]`，先 `target.permute(0,2,3,1,4).reshape(B,H*W,T*C)` 再算损失。直接 reshape 会把邻点误当成相邻时间。

# shape_transformations

拼接后 `[B,N,in_dim+space_dim] → [B,N,D] → [B,N,L]`。时间表 `[1,T,1,L]` 在批与点上共享。还原用 `y.reshape(B,H,W,T,out_dim)`，不要直接交换时间与网格轴。

若下游要求 `[B,T,C,H,W]`，使用 `y.reshape(B,H,W,T,C).permute(0,3,4,1,2)`。用每帧不同的常数及一个非对称标记点检查往返，能同时识别时间交错和网格转置。

# key_dependencies

PyTorch、onescience.modules.mlp.MLP.StandardMLP、onescience.modules.transformer.factformer_block.Factformer_block。

导入时分两层解析：空间块按 `structured_2D` 选 FactAttention2D，并按 StandardMLP 样式建前馈层。出现样式无法解析时先查 OneAttention、OneMlp 注册表；进入张量重排才失败则检查点数和头宽。

# common_modification_points

调历史长度要同步 in_dim；调 latent_multiplier 会改变传播器、展开层和解码器宽度。调最大步数改变时间表形状，加载旧权重前明确新增行初始化策略。

预测步数变化时优先调 forward 的 latent_steps。只有目标超过已训练的时间表长度才需要扩表；新行未受监督，不能把成功加载旧行当成长时预测能力。更换网格时必须更新 spatial_shape 并复核点序。

# implementation_risks

hidden_dim 必须能整除正整数 heads；最大步数必须为正，实际步数在 1 到上限之间。扁平点数相等不能保证 H/W 顺序正确。独立类不接受 Benchmark Model(args, device)。

若 N 一致但 H、W 被互换，reshape 仍可能成功，分轴权重却会作用于错误邻域。若 eval 下同一输入的一步结果与两步首切片不一致，先排查是否重建了随机模型、改变了预处理或意外处在训练模式。

# code_references

- `src/onescience/models/factformer/__init__.py`
- `src/onescience/models/factformer/factformer.py`

- `src/onescience/modules/transformer/factformer_block.py`：空间块、归一化和注意力选择。
- `src/onescience/modules/attention/factattention.py`：FactAttention2D.forward 的两次轴收缩。

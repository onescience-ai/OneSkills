# architecture_overview

ONO 独立点集算子将同一输入送入基函数和场值两条分支，通过协方差白化和低秩投影更新场值。

两条分支均从拼接后的特征出发，x 并非纯坐标分支。注意力更新 x，投影后的基再作用于 z。输入场发生变化时，即使网格固定也不能假定基矩阵可跨样本复用。

# parameter_scale

默认宽度 64、8 层、8 头、psi_dim=8。每层有 psi_dim 个 mu 系数及 psi_dim² 个协方差缓存元素；后者不属于可训练参数。placeholder 是长度为 hidden_dim 的参数。

记 r=psi_dim、D=hidden_dim。每层投影参数为 r(D+1)，另有 r 个可学习系数；二阶矩占 r² 个缓冲元素。r 翻倍使缓存增至四倍，稠密分解的主项约增至八倍。

# architecture_structure

两个独立 StandardMLP 编码 features；z 额外加可学习 placeholder。OrthogonalNeuralBlock 用注意力与残差 MLP 更新 x，投影后以 Cholesky 逆转置白化为 P。场更新为 `(P*softplus(mu))@(P.T@z)+z`，再归一化及映射，最后一层输出目标宽度。

设 Q 为未白化投影，将批与点合并后计算 C=QᵀQ/(BN)，没有减去均值。由 C=LLᵀ 得 P=QL⁻ᵀ。若 C 满秩且未加扰动，PᵀP/(BN)≈I。该关系针对合并后的训练批，不要求单个样本或评估批也满足。

# input_schema

`pos[B,N,space_dim]` 和 `fx[B,N,in_dim]`，默认拼接。in_dim=0 可省略 fx；此时建议保留坐标，避免零宽输入失去信息。

当 B=2、N=128、in_dim=3、space_dim=2 时，两路首层各接收 [2,128,5]。同批共享坐标要先显式扩展到相同批数，torch.cat 不会替用户广播。

# output_schema

只返回最后一个 z，形状 `[B,N,out_dim]`，不返回 x 或基矩阵。

最后一次 mlp2 将 D 投影到 out_dim；模型不对点做池化。若要得到区域积分，需在外部按物理单元面积加权；简单平均只对应等权采样。

# shape_transformations

两个 `[B,N,D]` 分支；P 为 `[B,N,psi_dim]`，先计算 `[B,psi_dim,D]` 系数再投回 N 个点。协方差按批与点合并统计。

先算 Pᵀz 再乘 P，不需显式分配 N×N 的投影矩阵。该部分代价随 N×r×D 增长；前面的注意力仍有独立开销，不能据此宣称整个模型总是线性复杂度。

# key_dependencies

PyTorch、StandardMLP、OrthogonalNeuralBlock、OneAttention 和 psd_safe_cholesky。

psd_safe_cholesky 负责分解失败时的对角扰动重试。扰动能缓解秩亏，不能修复 NaN。检查每层输入和投影的有限性应早于调节分解参数。

# common_modification_points

attn_type 精确接受 nystrom、linear、selfAttention，linear 走 galerkin。改变 psi_dim 同时改变投影、mu 和缓存；切换注意力需核对状态字典。

若 r>BN，训练二阶矩必然秩亏；反之也不保证满秩，重复点或近常量特征同样可能压低有效秩。先固定注意力类型比较不同 r 的谱，再比较注意力后端。

# implementation_risks

层数至少 1，宽度整除正整数头数。训练取当前批二阶矩并滑动更新 feature_cov，评估使用缓存。未训练的零缓存不能用于评估精度。

训练时缓存按 C_new=momentum×C_old+(1−momentum)×C_batch 更新，但白化使用当前批；评估则直接读取 C_old。仅关闭梯度仍会更新缓冲区，可能污染后续验证。

# code_references

- `src/onescience/models/ono/__init__.py`
- `src/onescience/models/ono/ono.py`

- `src/onescience/modules/transformer/orthogonal_neural_block.py`：注意力选择、滑动统计、分解和场更新。

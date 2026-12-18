# component_info

循环卷积内部层为一至三维场提供动态补边、转置卷积、带空间隐状态的 GRU 单步更新及残差块。

普通卷积通过前置补边控制输出长度，转置卷积则先放大后裁边。GRU 在同分辨率更新空间记忆，残差块负责通道和尺度变化；单元本身不会遍历整段序列。

# purpose

保留空间拓扑并沿通道混合输入和历史状态。_ConvLayer 负责卷积，_TransposeConvLayer 负责上采样和边界裁剪，_ConvResidualBlock 将主路与捷径相加。

若目标是在帧间保留固定网格的局部信息，选择 ConvGRU。若只需对一帧降采样，残差块已经包含捷径，不必引入跨样本状态或增加循环步数。

# input_schema

`x[B,C,*S]`，空间轴数与 dimension 一致。_ConvGRULayer 还需 `hidden[B,hidden_size,*S]`，两者批量、空间尺寸、设备及类型一致，无时间轴参数。

输入若为 [B,T,C,H,W]，先沿 dim=1 分帧。直接传给 dimension=3 会把 T 当通道、C 当空间轴，即使张量秩能通过检查，语义也已错误。

# output_schema

单步返回下一隐状态，形状与 hidden 相同。普通卷积每轴补边总量 `max(s*ceil(x/s)-s-x+k,0)`，奇数补边需核对两端。转置路径不能从降采样结果唯一推回原尺寸。

以轴长 15、核 3、步长 2 为例，普通卷积总补边 2，输出 8。再以 8 为输入做相同核和步长的转置卷积，原始长度 17，裁去 1 后为 16，无法自动恢复 15。需在编码阶段保存目标长度。

# parameters

`_ConvGRULayer(in_features, hidden_size, dimension, activation_fn=nn.ReLU())`。两个卷积均为核 3、步长 1。第一层输出 2 倍隐宽，经通道平分和 sigmoid 得 r,z；第二层输入 [x,r*h]，激活得到 n，输出 `(1-z)*n+z*h`。

残差块 stride=1 用核 3，stride=2 用核 4。gated=True 时第二层输出双倍通道并计算 a×sigmoid(b)；layer_normalization=True 对每个样本除批轴外的全部轴做无仿射归一化。begin_activation_fn=False 跳过初始激活及其前置归一化。

# key_dependencies

PyTorch Tensor、nn、functional、torch.special.expit。下划线类是内部接口，不能假定由包顶层导出。

GRU 以 dim=1 拼接 x、h，第一次卷积后按隐宽拆成两个门，而非输出两个独立状态。候选激活默认 ReLU，不能照搬标准 tanh GRU 的有界性假设。

# usage_and_risks

dimension 只能是 1、2、3。残差块不支持 stride>2，步长 2 时应单独验证奇数边长的捷径池化与主路是否同形。

捷径降采样用核 2、步长 2 的平均池化，奇数长度可能向下取整而主路向上取整。通道扩大时捷径在前端补零；通道缩小时代码没有投影，可能相加报错或因单通道广播得到错误宽度。应显式对齐两路。

# code_references

- `src/onescience/modules/layer/rnn/layers.py`

重点对照 _TransposeConvLayer.forward 的切片、_ConvGRULayer.forward 的门顺序及 _ConvResidualBlock.forward 的池化与通道补齐逻辑。

# component_info

OneDerivative 是求导算子的统一入口。构造时用 style 选择 FiniteDifference、FourierDerivative 或 AutogradDerivative，调用时把参数原样交给所选对象。前两个算子以规则栅格上的场为输入，第三个算子需要网络输出仍连接到坐标计算图。三个分支都按坐标或空间轴返回导数列表。

# purpose

- FiniteDifference 用分组卷积实现规则 Cartesian 网格上的中心差分。各通道独立求导，边缘用 replicate padding 补齐。
- FourierDerivative 对空间轴执行 FFT，逐轴乘以相应导数阶次的频率因子，再逆变换并取实部。
- AutogradDerivative 用向量–雅可比乘积从网络输出求坐标导数，适合坐标输入式 PINN。若需要单个输出分量的导数，应先选出该分量。

# input_schema

| 分支 | 参数 | 契约 |
| --- | --- | --- |
| FiniteDifference | u、dx | u 为 (B,C,*space)，支持 1～3 个空间轴。dx 可是广播到所有空间轴的标量，或按空间轴排列的序列 |
| FourierDerivative | u、domain_length | u 为 (B,C,*space)，各空间轴使用周期边界。物理长度按空间轴给出，标量会广播 |
| AutogradDerivative | u、coords | coords 为 (B,D) 且 requires_grad=True，u 必须由同一 coords 计算得到 |

# output_schema

- 网格分支的列表长度为 u.ndim - 2，每项与 u 形状一致，列表顺序与输入空间轴一致。
- 自动微分分支的列表长度为 D，每项由坐标梯度的一列切取得到，形状为 (B,1)。多通道 u 与全一 grad_outputs 做乘积，因此组合了输出通道的贡献。
- order=2 返回每条轴的纯二阶项。混合偏导需要另行计算。

# parameters

- 三个实现均接受 order=1 或 order=2，其他值在构造时抛出 ValueError。
- 差分一阶和二阶卷积模板分别按 1/(2dx) 和 1/dx² 缩放。长度序列的顺序与通道轴后的空间布局一致。
- Fourier 使用 domain_length 确定物理波数。实现手工构造波数序列，需分别校验实际网格长度下的频率排列，包括奇数长度。
- 自动微分的 create_graph 默认为 True。如果导数参与损失或仍需继续求导，要保留所需计算图。

# key_dependencies

PyTorch 的 autograd.grad、分组 conv1d/2d/3d、replicate padding 和 FFT。OneDerivative 通过 modules._lazy 中的注册分发工具实例化具体实现。

# usage_and_risks

- 差分边界使用重复边界值。线性场的内点导数可作为首个检查，但边缘应按实际填充单独验收。
- FFT 路线依赖周期场，域长应使用物理周期长度。偶数长度的低频正弦场可用于校验符号与比例。奇数长度要单列回归算例，因为波数排列由源码手工拼接。
- AutogradDerivative 需要原始坐标仍在图中。requires_grad=True 只能保证坐标可求导，u 与该张量的依赖还须真实存在。

# code_references

OneScience 提交 44d7f1e7876f74b109b195415e9cad75154101fb。

- src/onescience/modules/derivative/onederivative.py:6
- src/onescience/modules/derivative/autograd_derivative.py:27
- src/onescience/modules/derivative/finite_difference.py:40
- src/onescience/modules/derivative/fourier_derivative.py:27

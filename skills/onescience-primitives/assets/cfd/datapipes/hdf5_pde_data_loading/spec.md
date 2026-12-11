# HDF5 PDE 训练数据接口

适用于时空结构明确的规则网格 PDE 数据，尤其是读取 PDEBench 类 HDF5 来训练神经算子。稳态 `input`/`output` 数据按其已绑定契约读取。带嵌套轨迹组或非规则网格的文件需要自己的适配和轴定义。

| 文件布局 | 绑定信息 | 验证 |
|---|---|---|
| 单张量，例如 `tensor` | Dataset 路径和真实轴顺序。上游示例是 `[N,T,X,C]` 或单变量 `[N,T,X]`。 | 核对样本、时间、空间和变量含义。只在确认单变量时添加单通道轴。 |
| 独立变量，例如 `density`、`Vx`、`pressure` | 显式列出 Dataset 路径、变量顺序、单位及其坐标和轨迹身份。 | 核对各变量的轴、网格、样本和时间索引，兼容后按规定顺序堆叠。 |

`[N,X,T,C]` 是上游示例的输出布局。当前训练入口声明的轴顺序是目标契约，其他空间轴依其定义保留。文件的 shape、dtype、chunks 和键名提供结构证据，坐标、样本身份、单位和轴语义需要数据来源、元信息或明确的调用约束。

[OpenScience 布局示例](https://github.com/synthetic-sciences/openscience/blob/fea7c5e8c5b710069a765cb07fbfea844440fb6b/backend/cli/skills/data-engineering/hdf5-pde-data-loading/SKILL.md#L20) · [h5py 3.14 Dataset](https://github.com/h5py/h5py/blob/3.14.0/docs/high/dataset.rst)

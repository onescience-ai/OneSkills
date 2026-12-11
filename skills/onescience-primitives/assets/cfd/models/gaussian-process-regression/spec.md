# architecture_overview

以 GPyTorch 精确高斯过程做标量回归，GPPLUS 扩展分类变量嵌入和可配置均值。

`GPR` 的成员中，`covar_module` 对应 `kernels.ScaleKernel`。`src/onescience/models/GPs/gpregression.py:18`

# parameter_scale

精确 GP 的核矩阵按训练观测对构造，矩阵规模随训练样本数增长。

- `GPR` 的构造或函数参数包括 `correlation_kernel`、`train_x`、`train_y`、`noise_indices`、`noise=0.0001`、`fix_noise=False`、`lb_noise=1e-12`。`src/onescience/models/GPs/gpregression.py:18`
- `GPPLUS` 的构造或函数参数包括 `lv_dim=2`、`NN_layers=[]`、`NN_layers_base=[4, 4]`、`basis_function_size=None`、`dtype=torch.float32`、`train_x`、`train_y`、`collocation_x`、`qual_ind_lev={}`。`src/onescience/models/GPs/gpplus_model.py:56`

# architecture_structure

输入变量 → 均值和核函数 → 精确 GP 后验。GPPLUS 可先把类别列映射到连续表示。

- `GPR` 的构造成员包括 `covar_module`（`kernels.ScaleKernel`）。`src/onescience/models/GPs/gpregression.py:18`
- `GPPLUS` 的构造成员包括 `mean_module`（`gpytorch.means.ConstantMean`）。`src/onescience/models/GPs/gpplus_model.py:56`

# input_schema

训练设计矩阵与标量观测，GPPLUS 还接收类别列配置。

- `GPR.forward` 的形参包括 `x`。`src/onescience/models/GPs/gpregression.py:119`
- `GPR.predict` 的形参包括 `x`、`return_std`、`include_noise`。`src/onescience/models/GPs/gpregression.py:124`
- `GPPLUS.forward` 的形参包括 `x`。`src/onescience/models/GPs/gpplus_model.py:328`
- `GPPLUS.predict` 的形参包括 `Xtest`、`return_std`、`include_noise`。`src/onescience/models/GPs/gpplus_model.py:385`

# output_schema

forward 给出多元正态分布，predict 提供预测均值及可选标准差。

- `GPR.forward` 的源码返回分支包括 `MultivariateNormal(mean_x, covar_x)`。`src/onescience/models/GPs/gpregression.py:119`
- `GPR.predict` 的源码返回分支包括 元组 `(out_mean, out_std)`、`out_mean`。`src/onescience/models/GPs/gpregression.py:124`
- `GPPLUS.forward` 的源码返回分支包括 `MultivariateNormal(mean_x, covar_x)`。`src/onescience/models/GPs/gpplus_model.py:328`
- `GPPLUS.predict` 的源码返回分支包括 `super().predict(Xtest, return_std=return_std, include_noise=include_noise)`。`src/onescience/models/GPs/gpplus_model.py:385`

# shape_transformations

测试样本数决定后验均值向量长度。需要观测预测时按 predict 的噪声选项解释标准差。

- `GPPLUS.forward` 中 `x` 取 `x.reshape(-1, x.shape[-1])`，`x` 取 `torch.cat([embeddings[0], x[..., self.quant_index]], dim=-1)`，`x` 取 `x.reshape(*xsize[:-1], -1)`，`mean_x` 取 `multi_mean(x, x_forward_raw)[:, 0].reshape(-1)`，`mean_x` 取 `multi_mean(x, x_forward_raw)[:, 1].reshape(-1)`。`src/onescience/models/GPs/gpplus_model.py:328`

# key_dependencies

相关源码可见外部导入 `gpytorch`、`matplotlib`、`numpy`、`pandas`、`torch`。

OneScience 内部导入包括 `onescience.utils.GP_TO`。

# common_modification_points

更改类别列或核函数前，记录设计矩阵的列顺序。更改目标归一化时，在物理量尺度上再计算指标。

- `GPR.forward` 调用的对象成员包括 `mean_module`、`covar_module`。`src/onescience/models/GPs/gpregression.py:119`
- `GPR.predict` 调用的对象成员包括 `likelihood`。`src/onescience/models/GPs/gpregression.py:124`
- `GPPLUS.forward` 调用的对象成员包括 `transform_categorical`、`A_matrix[i]`、`covar_module`。`src/onescience/models/GPs/gpplus_model.py:328`

# implementation_risks

保留数值变量与类别变量的索引以及训练观测的标准化。预测分布与观测似然的噪声含义要区分。

- `GPR` 构造阶段条件 `not torch.is_tensor(train_x)` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`
- `GPR` 构造阶段条件 `not torch.is_tensor(train_y)` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`
- `GPR` 构造阶段条件 `train_x.shape[0] != train_y.shape[0]` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`
- `GPR` 构造阶段条件 `not isinstance(correlation_kernel, gpytorch.kernels.Kernel)` 成立时抛出 `RuntimeError`。`src/onescience/models/GPs/gpregression.py:18`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.gaussian-process-regression`。

- `src/onescience/models/GPs/gpregression.py`
- `src/onescience/models/GPs/gpplus_model.py`

# component_info

使用自动微分、有限差分、有限体积或 Fourier 求散度。

实现入口包括 `AutogradDivergence`, `FiniteDifferenceDivergence`, `FiniteVolumeDivergence`, `FourierDivergence`, `OneDivergence`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先用解析向量场验证散度。有限体积路线额外对比边界总通量和域内积分。

- `FiniteVolumeDivergence.forward` 调用的对象成员包括 `_face_flux_1d`。`src/onescience/modules/divergence/finite_volume_div.py:75`
- `OneDivergence.forward` 调用的对象成员包括 `divergence`。`src/onescience/modules/divergence/onedivergence.py:43`

# input_schema

向量场或可微坐标，有限体积入口使用规则网格上的通量计算。

- `AutogradDivergence.forward` 的形参包括 `v`、`coords`。`src/onescience/modules/divergence/autograd_div.py:24`
- `FiniteDifferenceDivergence.forward` 的形参包括 `v`。`src/onescience/modules/divergence/finite_difference_div.py:42`
- `FiniteVolumeDivergence.forward` 的形参包括 `v`。`src/onescience/modules/divergence/finite_volume_div.py:75`
- `FourierDivergence.forward` 的形参包括 `v`。`src/onescience/modules/divergence/fourier_div.py:25`

# output_schema

每个位置的标量散度场。

- `AutogradDivergence.forward` 的源码返回分支包括 `div`。`src/onescience/modules/divergence/autograd_div.py:24`
- `FiniteDifferenceDivergence.forward` 的源码返回分支包括 `div`。`src/onescience/modules/divergence/finite_difference_div.py:42`
- `FiniteVolumeDivergence.forward` 的源码返回分支包括 `div`。`src/onescience/modules/divergence/finite_volume_div.py:75`
- `FourierDivergence.forward` 的源码返回分支包括 `div`。`src/onescience/modules/divergence/fourier_div.py:25`
- `OneDivergence.forward` 的源码返回分支包括 `self.divergence(*args, **kwargs)`。`src/onescience/modules/divergence/onedivergence.py:43`

# parameters

OneDivergence 按 style 分发。已注册 FiniteDifference、FourierDerivative、AutogradDerivative 和 FiniteVolume。

- `AutogradDivergence` 的构造或函数参数包括 `create_graph=True`。`src/onescience/modules/divergence/autograd_div.py:5`
- `FiniteDifferenceDivergence` 的构造或函数参数包括 `dx`。`src/onescience/modules/divergence/finite_difference_div.py:19`
- `FiniteVolumeDivergence` 的构造或函数参数包括 `dx`。`src/onescience/modules/divergence/finite_volume_div.py:8`
- `FourierDivergence` 的构造或函数参数包括 `domain_length`。`src/onescience/modules/divergence/fourier_div.py:7`
- `OneDivergence` 的构造或函数参数包括 `style`。`src/onescience/modules/divergence/onedivergence.py:25`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

核对向量分量轴和实际网格度量。有限体积按通量、面法向、面积及体积组织输入。

- `AutogradDivergence.forward` 条件 `not coords.requires_grad` 成立时抛出 `RuntimeError`。`src/onescience/modules/divergence/autograd_div.py:24`
- `AutogradDivergence.forward` 条件 `v.shape[-1] != dim` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/autograd_div.py:24`
- `FiniteDifferenceDivergence.forward` 条件 `spatial_ndim < 1` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_difference_div.py:42`
- `FiniteDifferenceDivergence.forward` 条件 `vec_dim != spatial_ndim` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_difference_div.py:42`
- `FiniteDifferenceDivergence.forward` 条件 `len(dx_list) != spatial_ndim` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_difference_div.py:42`
- `FiniteVolumeDivergence.forward` 条件 `spatial_ndim < 1` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_volume_div.py:75`
- `FiniteVolumeDivergence.forward` 条件 `vec_dim != spatial_ndim` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_volume_div.py:75`
- `FiniteVolumeDivergence.forward` 条件 `len(dx_list) != spatial_ndim` 成立时抛出 `ValueError`。`src/onescience/modules/divergence/finite_volume_div.py:75`

向量分量与导数轴一一对应。网格各轴间距与变量量纲需要设置清楚。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.divergence-operators`。

- `src/onescience/modules/divergence/autograd_div.py`
- `src/onescience/modules/divergence/finite_difference_div.py`
- `src/onescience/modules/divergence/finite_volume_div.py`
- `src/onescience/modules/divergence/fourier_div.py`
- `src/onescience/modules/divergence/onedivergence.py`

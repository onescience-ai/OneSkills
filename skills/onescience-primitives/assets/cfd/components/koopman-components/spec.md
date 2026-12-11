# component_info

Koopman 模型的状态编码和谱推进组件。

实现入口包括 `EncoderMLP`, `DecoderMLP`, `EncoderConv1D`, `KoopmanOperator1D`, `KoopmanOperator2D`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先以可解析模态核对演化，再通过解码器比较重建和多步误差。

- `EncoderMLP.forward` 调用的对象成员包括 `layer`。`src/onescience/modules/koopman/encoding.py:23`
- `DecoderMLP.forward` 调用的对象成员包括 `layer`。`src/onescience/modules/koopman/encoding.py:35`
- `EncoderConv1D.forward` 调用的对象成员包括 `layer`。`src/onescience/modules/koopman/encoding.py:47`
- `KoopmanOperator1D.forward` 调用的对象成员包括 `time_marching`。`src/onescience/modules/koopman/spectral.py:31`
- `KoopmanOperator2D.forward` 调用的对象成员包括 `time_marching`。`src/onescience/modules/koopman/spectral.py:77`

# input_schema

与构造模态数和轴布局匹配的场或潜在状态。

- `EncoderMLP.forward` 的形参包括 `x`。`src/onescience/modules/koopman/encoding.py:23`
- `DecoderMLP.forward` 的形参包括 `x`。`src/onescience/modules/koopman/encoding.py:35`
- `EncoderConv1D.forward` 的形参包括 `x`。`src/onescience/modules/koopman/encoding.py:47`
- `KoopmanOperator1D.forward` 的形参包括 `x`。`src/onescience/modules/koopman/spectral.py:31`
- `KoopmanOperator2D.forward` 的形参包括 `x`。`src/onescience/modules/koopman/spectral.py:77`

# output_schema

编码后的潜在场或经谱演化的状态。

- `EncoderMLP.forward` 的源码返回分支包括 `self.layer(x)`。`src/onescience/modules/koopman/encoding.py:23`
- `DecoderMLP.forward` 的源码返回分支包括 `self.layer(x)`。`src/onescience/modules/koopman/encoding.py:35`
- `EncoderConv1D.forward` 的源码返回分支包括 `self.layer(x.permute(0, 2, 1)).permute(0, 2, 1)`。`src/onescience/modules/koopman/encoding.py:47`
- `KoopmanOperator1D.forward` 的源码返回分支包括 `torch.fft.irfft(out_ft, n=x.size(-1))`。`src/onescience/modules/koopman/spectral.py:31`
- `KoopmanOperator2D.forward` 的源码返回分支包括 `torch.fft.irfft2(out_ft, s=(x.size(-2), x.size(-1)))`。`src/onescience/modules/koopman/spectral.py:77`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `EncoderMLP` 的构造或函数参数包括 `op_size`、`t_len`。`src/onescience/modules/koopman/encoding.py:15`
- `DecoderMLP` 的构造或函数参数包括 `op_size`、`t_len`。`src/onescience/modules/koopman/encoding.py:27`
- `EncoderConv1D` 的构造或函数参数包括 `op_size`、`t_len`。`src/onescience/modules/koopman/encoding.py:39`
- `KoopmanOperator1D` 的构造或函数参数包括 `op_size`、`modes_x=16`。`src/onescience/modules/koopman/spectral.py:7`
- `KoopmanOperator2D` 的构造或函数参数包括 `op_size`、`modes_x=12`、`modes_y=12`。`src/onescience/modules/koopman/spectral.py:46`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

保留训练用网格和截断模态，多步推进时检查漂移。

- `KoopmanOperator1D` 构造阶段条件 `min(self.op_size, self.modes_x) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:7`
- `KoopmanOperator1D.forward` 条件 `x.ndim != 3 or x.shape[1] != self.op_size` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:31`
- `KoopmanOperator2D` 构造阶段条件 `min(self.op_size, self.modes_x, self.modes_y) < 1` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:46`
- `KoopmanOperator2D.forward` 条件 `x.ndim != 4 or x.shape[1] != self.op_size` 成立时抛出 `ValueError`。`src/onescience/modules/koopman/spectral.py:77`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.koopman-components`。

- `src/onescience/modules/koopman/encoding.py`
- `src/onescience/modules/koopman/spectral.py`

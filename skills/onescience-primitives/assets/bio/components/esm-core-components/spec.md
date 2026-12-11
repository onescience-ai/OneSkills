# component_info

ESM 的表征层、归一化和输出头。

实现入口包括 `gelu`, `symmetrize`, `apc`, `ESM1LayerNorm`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

根据所选 ESM 变体解释层输出，检查词表以及有效序列位置。

# input_schema

模型版本定义的 token 表征、padding 或注意力统计。

- `gelu` 的形参包括 `x`。`src/onescience/modules/esm/functional.py:11`
- `symmetrize` 的形参包括 `x`。`src/onescience/modules/esm/functional.py:16`
- `apc` 的形参包括 `x`。`src/onescience/modules/esm/functional.py:21`
- `ESM1LayerNorm.forward` 的形参包括 `x`。`src/onescience/modules/esm/layer_norm.py:23`

# output_schema

归一化特征、模型头输出或接触估计。

- `gelu` 的源码返回分支包括 `x * 0.5 * (1.0 + torch.erf(x / math.sqrt(2.0)))`。`src/onescience/modules/esm/functional.py:11`
- `symmetrize` 的源码返回分支包括 `x + x.transpose(-1, -2)`。`src/onescience/modules/esm/functional.py:16`
- `apc` 的源码返回分支包括 `normalized`。`src/onescience/modules/esm/functional.py:21`
- `ESM1LayerNorm.forward` 的源码返回分支包括 `x`。`src/onescience/modules/esm/layer_norm.py:23`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `gelu` 的构造或函数参数包括 `x`。`src/onescience/modules/esm/functional.py:11`
- `symmetrize` 的构造或函数参数包括 `x`。`src/onescience/modules/esm/functional.py:16`
- `apc` 的构造或函数参数包括 `x`。`src/onescience/modules/esm/functional.py:21`
- `ESM1LayerNorm` 的构造或函数参数包括 `hidden_size`、`eps=1e-12`、`affine=True`。`src/onescience/modules/esm/layer_norm.py:10`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

使用与具体 ESM 模型版本和词表配套的表示。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.components.esm-core-components`。

- `src/onescience/modules/esm/functional.py`
- `src/onescience/modules/esm/layer_norm.py`

# component_info

DNABERT-2 的注意力后端和序列嵌入池化。

实现入口包括 `torch_qkvpacked_attention`, `pool_hidden_states`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

核对 mask 与词表版本，在含 padding 的表示上检查有效 token 轴。

# input_schema

配套模型的序列表征或 attention mask。

- `torch_qkvpacked_attention` 的形参包括 `qkv`、`bias`、`causal`、`softmax_scale`。`src/onescience/modules/attention/dnabert2attention.py:8`
- `pool_hidden_states` 的形参包括 `hidden_states`、`attention_mask`、`mode`。`src/onescience/modules/pooling/dnabert2pooling.py:8`

# output_schema

所选注意力或池化实现得到的序列表征。

- `torch_qkvpacked_attention` 的源码返回分支包括 `attention.to(input_dtype)`。`src/onescience/modules/attention/dnabert2attention.py:8`
- `pool_hidden_states` 的源码返回分支包括 `hidden_states[:, 0]`、`(hidden_states * weights).sum(dim=1) / denominator`、`hidden_states.masked_fill(~mask, minimum).max(dim=1).values`。`src/onescience/modules/pooling/dnabert2pooling.py:8`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `torch_qkvpacked_attention` 的构造或函数参数包括 `softmax_scale=None`、`qkv`、`bias=None`、`causal=False`。`src/onescience/modules/attention/dnabert2attention.py:8`
- `pool_hidden_states` 的构造或函数参数包括 `attention_mask`、`mode='mean'`、`hidden_states`。`src/onescience/modules/pooling/dnabert2pooling.py:8`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

针对表示分析保留模型和词表版本。池化时明确 padding 和特殊 token 的处理。

- `torch_qkvpacked_attention` 条件 `qkv.ndim != 5 or qkv.shape[2] != 3` 成立时抛出 `ValueError`。`src/onescience/modules/attention/dnabert2attention.py:8`
- `pool_hidden_states` 条件 `hidden_states.ndim != 3` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/dnabert2pooling.py:8`
- `pool_hidden_states` 条件 `attention_mask.shape != hidden_states.shape[:2]` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/dnabert2pooling.py:8`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.components.dnabert2-components`。

- `src/onescience/modules/attention/dnabert2attention.py`
- `src/onescience/modules/pooling/dnabert2pooling.py`

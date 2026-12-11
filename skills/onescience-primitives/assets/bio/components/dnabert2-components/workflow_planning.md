# description

DNABERT-2 的注意力后端和序列嵌入池化。

# when_to_use

选择 `torch_qkvpacked_attention`, `pool_hidden_states` 所属实现时，需要按任务数据和预期输出核对下列条件。

核对 mask 与词表版本，在含 padding 的表示上检查有效 token 轴。

# inputs

配套模型的序列表征或 attention mask。

`torch_qkvpacked_attention` 的形参包括 `qkv`、`bias`、`causal`、`softmax_scale`。`src/onescience/modules/attention/dnabert2attention.py:8`

# outputs

所选注意力或池化实现得到的序列表征。

`torch_qkvpacked_attention` 的源码返回分支包括 `attention.to(input_dtype)`。`src/onescience/modules/attention/dnabert2attention.py:8`

# procedure

1. 记录所用模型或词表版本、有效位置掩码与比较样本的分组策略。
2. 核对 mask 与词表版本，在含 padding 的表示上检查有效 token 轴。
3. 检查输出项逐个对应输入样本及目标语义，再按所属任务计算质量或表征指标。

# constraints

针对表示分析保留模型和词表版本。池化时明确 padding 和特殊 token 的处理。

- `torch_qkvpacked_attention` 条件 `qkv.ndim != 5 or qkv.shape[2] != 3` 成立时抛出 `ValueError`。`src/onescience/modules/attention/dnabert2attention.py:8`
- `pool_hidden_states` 条件 `hidden_states.ndim != 3` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/dnabert2pooling.py:8`
- `pool_hidden_states` 条件 `attention_mask.shape != hidden_states.shape[:2]` 成立时抛出 `ValueError`。`src/onescience/modules/pooling/dnabert2pooling.py:8`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

当表征或字段无法对齐时，先定位配套版本和有效位置定义，再对照已知输出检查字段语义。

入口不匹配时，从首个失败形参或字段追到实际实现。`torch_qkvpacked_attention` 的形参包括 `qkv`、`bias`、`causal`、`softmax_scale`。`src/onescience/modules/attention/dnabert2attention.py:8`

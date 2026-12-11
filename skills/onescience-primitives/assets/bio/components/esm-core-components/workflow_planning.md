# description

ESM 的表征层、归一化和输出头。

# when_to_use

选择 `gelu`, `symmetrize`, `apc`, `ESM1LayerNorm` 所属实现时，需要按任务数据和预期输出核对下列条件。

根据所选 ESM 变体解释层输出，检查词表以及有效序列位置。

# inputs

模型版本定义的 token 表征、padding 或注意力统计。

`gelu` 的形参包括 `x`。`src/onescience/modules/esm/functional.py:11`

# outputs

归一化特征、模型头输出或接触估计。

`gelu` 的源码返回分支包括 `x * 0.5 * (1.0 + torch.erf(x / math.sqrt(2.0)))`。`src/onescience/modules/esm/functional.py:11`

# procedure

1. 记录所用模型或词表版本、有效位置掩码与比较样本的分组策略。
2. 根据所选 ESM 变体解释层输出，检查词表以及有效序列位置。
3. 检查输出项逐个对应输入样本及目标语义，再按所属任务计算质量或表征指标。

# constraints

使用与具体 ESM 模型版本和词表配套的表示。

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

当表征或字段无法对齐时，先定位配套版本和有效位置定义，再对照已知输出检查字段语义。

入口不匹配时，从首个失败形参或字段追到实际实现。`gelu` 的形参包括 `x`。`src/onescience/modules/esm/functional.py:11`

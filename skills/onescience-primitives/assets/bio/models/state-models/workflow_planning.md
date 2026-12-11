# description

State 包公开虚拟细胞状态嵌入、表达响应预测和多种基线。

# when_to_use

在单细胞表达评估中分别选择状态嵌入和转移预测。两者评估目标与批数据约定分别复核。

# inputs

细胞状态嵌入使用 token 表征及 mask。转移模型使用含对照表达和扰动表示的批数据。

`StateEmbeddingModel.forward` 的形参包括 `src`、`mask`、`counts`、`dataset_nums`。`src/onescience/models/state/embedding/model.py:283`

# outputs

细胞状态表示或对照到目标表达的预测。

`StateEmbeddingModel.forward` 的源码返回分支包括 元组 `(gene_output, embedding, dataset_emb)`。`src/onescience/models/state/embedding/model.py:283`

# procedure

1. 记录所用模型或词表版本、有效位置掩码与比较样本的分组策略。
2. 按数据契约确定对照和分组，再分别评估潜在表示与转移对目标表达的预测。
3. 核对状态输出和输入细胞关联。比较预测位置时使用同一表达特征空间及严格的对照划分。

# constraints

状态嵌入与响应预测各有输入配置。对照细胞、表达特征空间和分组依据须配套。

- `StateTransitionPerturbationModel` 构造阶段条件 `self.batch_predictor_num_classes is None` 成立时抛出 `ValueError`。`src/onescience/models/state/transition/implementations/state_transition.py:99`
- `StateTransitionPerturbationModel` 构造阶段条件 `self.batch_token_num_classes is None` 成立时抛出 `ValueError`。`src/onescience/models/state/transition/implementations/state_transition.py:99`
- `StateTransitionPerturbationModel` 构造阶段条件 `gene_names is None` 成立时抛出 `ValueError`。`src/onescience/models/state/transition/implementations/state_transition.py:99`

# next_phase_recommendation

更改输出基因空间或对照分组时先验证模型字典和评估对齐。

# fallback

当表征或字段无法对齐时，先定位配套版本和有效位置定义，再对照已知输出检查字段语义。

入口不匹配时，从首个失败形参或字段追到实际实现。`StateEmbeddingModel.forward` 的形参包括 `src`、`mask`、`counts`、`dataset_nums`。`src/onescience/models/state/embedding/model.py:283`

# description

单细胞多任务包装使用 Geneformer 编码基因 token，再对细胞级表示接入任务头。

# when_to_use

使用现成 Geneformer 表征执行细胞级多任务预测。适合已有词表、训练头和任务标签映射的数据。

# inputs

基因 input_ids、attention_mask 及可选多任务标签。

`AttentionPool.forward` 的形参包括 `hidden_states`、`attention_mask`。`src/onescience/models/geneformer/mtl/model.py:16`

# outputs

经过细胞级池化的多任务结果，可带训练标签对应的损失。

`AttentionPool.forward` 的源码返回分支包括 `pooled_output`。`src/onescience/models/geneformer/mtl/model.py:16`

# procedure

1. 记录所用模型或词表版本、有效位置掩码与比较样本的分组策略。
2. 检查词表和 mask 的配套关系，再按供体分组验证任务头和标签映射。
3. 以对应 mask 检查 padding 对池化的影响。将标签和输出任务键逐项匹配，并按供体或来源分组评估。

# constraints

保留单细胞词表、预处理和权重的配套关系。按细胞或供体划分测试集时核对标签泄漏。

- `GeneformerMultiTask` 构造阶段条件 `use_task_weights and (task_weights is None or len(task_weights) != len(num_labels_list))` 成立时抛出 `ValueError`。`src/onescience/models/geneformer/mtl/model.py:27`

# next_phase_recommendation

更换任务头时对齐标签字典和损失解释。更换词表时使用与骨干权重配套的映射。

# fallback

当表征或字段无法对齐时，先定位配套版本和有效位置定义，再对照已知输出检查字段语义。

入口不匹配时，从首个失败形参或字段追到实际实现。`AttentionPool.forward` 的形参包括 `hidden_states`、`attention_mask`。`src/onescience/models/geneformer/mtl/model.py:16`

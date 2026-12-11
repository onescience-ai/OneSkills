# description

单细胞模型将基因 token 与表达值嵌入在 Transformer 中融合，分普通、多组学和表达生成接口。

# when_to_use

使用配套基因词表评估细胞表示或分析表达结果时，根据任务选择普通、多组学或表达入口。

# inputs

配套基因 ID、表达值、padding mask，以及所用模型头需要的批次或模态信息。

`TransformerModel.generate` 的形参包括 `cell_emb`、`src`、`values`、`src_key_padding_mask`、`gen_iters`、`batch_labels`。`src/onescience/models/scgpt/model.py:227`

# outputs

按普通、多组学或生成入口返回表达、细胞表征或任务头结果。

`TransformerModel.generate` 的源码返回分支包括 `output`。`src/onescience/models/scgpt/model.py:227`

# procedure

1. 记录所用模型或词表版本、有效位置掩码与比较样本的分组策略。
2. 先校验模型目录、词表及归一化，再按所需头核对输出键和样本分组。
3. 分别对照表达预测字段和细胞表征字段，检查 padding 位置及批次组织。

# constraints

词表、表达预处理、padding、批次标签和模型目录须配套。按任务核对结果字段。

- `TransformerModel` 构造阶段条件 `self.input_emb_style not in ['category', 'continuous', 'scaling']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/model.py:21`
- `TransformerModel` 构造阶段条件 `cell_emb_style not in ['cls', 'avg-pool', 'w-pool']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/model.py:21`
- `TransformerModel` 构造阶段断言 `n_input_bins > 0`。`src/onescience/models/scgpt/model.py:21`

# next_phase_recommendation

更换模态、任务头或输入值编码时同时核对已有权重、词表和输入值预处理。

# fallback

当表征或字段无法对齐时，先定位配套版本和有效位置定义，再对照已知输出检查字段语义。

入口不匹配时，从首个失败形参或字段追到实际实现。`TransformerModel.generate` 的形参包括 `cell_emb`、`src`、`values`、`src_key_padding_mask`、`gen_iters`、`batch_labels`。`src/onescience/models/scgpt/model.py:227`

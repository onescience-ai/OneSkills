# architecture_overview

单细胞多任务包装使用 Geneformer 编码基因 token，再对细胞级表示接入任务头。

`AttentionPool` 的成员中，`attention_weights` 对应 `nn.Parameter`。`src/onescience/models/geneformer/mtl/model.py:6`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `AttentionPool` 的构造或函数参数包括 `hidden_size`。`src/onescience/models/geneformer/mtl/model.py:6`
- `GeneformerMultiTask` 的构造或函数参数包括 `dropout_rate=0.1`、`max_layers_to_freeze=0`、`use_attention_pooling=False`、`pretrained_path`、`num_labels_list`、`use_task_weights=False`、`task_weights=None`。`src/onescience/models/geneformer/mtl/model.py:27`

# architecture_structure

Geneformer 编码基因 token。AttentionPool 聚合有效 token，再由多任务头输出预测。

- `AttentionPool` 的构造成员包括 `attention_weights`（`nn.Parameter`）。`src/onescience/models/geneformer/mtl/model.py:6`
- `GeneformerMultiTask` 的构造成员包括 `config`（`BertConfig.from_pretrained`）、`bert`（`BertModel.from_pretrained`）、`dropout`（`nn.Dropout`）、`classification_heads`（`nn.ModuleList`）。`src/onescience/models/geneformer/mtl/model.py:27`

# input_schema

基因 input_ids、attention_mask 及可选多任务标签。

- `AttentionPool.forward` 的形参包括 `hidden_states`、`attention_mask`。`src/onescience/models/geneformer/mtl/model.py:16`
- `GeneformerMultiTask.forward` 的形参包括 `input_ids`、`attention_mask`、`labels`。`src/onescience/models/geneformer/mtl/model.py:76`

# output_schema

经过细胞级池化的多任务结果，可带训练标签对应的损失。

- `AttentionPool.forward` 的源码返回分支包括 `pooled_output`。`src/onescience/models/geneformer/mtl/model.py:16`
- `GeneformerMultiTask.forward` 的源码返回分支包括 元组 `(total_loss, logits, losses if labels is not None else logits)`。`src/onescience/models/geneformer/mtl/model.py:76`

# shape_transformations

输入从批次×基因 token 变为每细胞表示。注意力掩码在池化时约束有效 token。

# key_dependencies

相关源码可见外部导入 `torch`、`transformers`。

# common_modification_points

更换任务头时对齐标签字典和损失解释。更换词表时使用与骨干权重配套的映射。

- `GeneformerMultiTask.forward` 调用的对象成员包括 `bert`、`attention_pool`、`dropout`。`src/onescience/models/geneformer/mtl/model.py:76`

# implementation_risks

保留单细胞词表、预处理和权重的配套关系。按细胞或供体划分测试集时核对标签泄漏。

- `GeneformerMultiTask` 构造阶段条件 `use_task_weights and (task_weights is None or len(task_weights) != len(num_labels_list))` 成立时抛出 `ValueError`。`src/onescience/models/geneformer/mtl/model.py:27`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.models.geneformer`。

- `src/onescience/models/geneformer/mtl/model.py`

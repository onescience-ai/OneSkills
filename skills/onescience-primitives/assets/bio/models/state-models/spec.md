# architecture_overview

State 包公开虚拟细胞状态嵌入、表达响应预测和多种基线。

`StateEmbeddingModel` 的成员中，`cls_token` 对应 `nn.Parameter`、`encoder` 对应 `nn.Sequential`、`transformer_encoder` 对应 `FlashTransformerEncoder`、`decoder` 对应 `nn.Sequential`、`binary_decoder` 对应 `nn.Sequential`。`src/onescience/models/state/embedding/model.py:56`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `StateEmbeddingModel` 的构造或函数参数包括 `token_dim`、`d_model`、`nlayers`、`output_dim`、`dropout=0.0`、`warmup_steps=0`、`emb_size=5120`、`nhead`、`d_hid`。`src/onescience/models/state/embedding/model.py:56`
- `StateTransitionPerturbationModel` 的构造或函数参数包括 `input_dim`、`hidden_dim`、`output_dim`、`pert_dim`、`batch_dim=None`、`gene_dim=None`、`basal_mapping_strategy='random'`、`predict_residual=True`、`distributional_loss='energy'`。`src/onescience/models/state/transition/implementations/state_transition.py:99`

# architecture_structure

StateEmbeddingModel 编码单细胞状态，转移模型结合基线表达与条件表示预测目标表达。

- `StateEmbeddingModel` 的构造成员包括 `cls_token`（`nn.Parameter`）、`encoder`（`nn.Sequential`）、`transformer_encoder`（`FlashTransformerEncoder`）、`decoder`（`nn.Sequential`）、`binary_decoder`（`nn.Sequential`）、`bin_encoder`（`nn.Embedding`）、`count_encoder`（`nn.Sequential`）。`src/onescience/models/state/embedding/model.py:56`
- `StateTransitionPerturbationModel` 的构造成员包括 `n_encoder_layers`（`kwargs.get`）、`n_decoder_layers`（`kwargs.get`）、`activation_class`（`get_activation_class`）、`cell_sentence_len`（`kwargs.get`）、`decoder_loss_weight`（`kwargs.get`）、`regularization`（`kwargs.get`）、`detach_decoder`（`kwargs.get`）。`src/onescience/models/state/transition/implementations/state_transition.py:99`

# input_schema

细胞状态嵌入使用 token 表征及 mask。转移模型使用含对照表达和扰动表示的批数据。

- `StateEmbeddingModel.forward` 的形参包括 `src`、`mask`、`counts`、`dataset_nums`。`src/onescience/models/state/embedding/model.py:283`
- `StateTransitionPerturbationModel.forward` `batch` 中直接读取 `pert_emb`、`ctrl_cell_emb`、`batch`。`src/onescience/models/state/transition/implementations/state_transition.py:396`
- `StateTransitionPerturbationModel.predict_step` 的形参包括 `batch`、`batch_idx`、`padded`。`src/onescience/models/state/transition/implementations/state_transition.py:764`

# output_schema

细胞状态表示或对照到目标表达的预测。

- `StateEmbeddingModel.forward` 的源码返回分支包括 元组 `(gene_output, embedding, dataset_emb)`。`src/onescience/models/state/embedding/model.py:283`
- `StateTransitionPerturbationModel.forward` 的源码返回分支包括 元组 `(output, confidence_pred)`、`output`。`src/onescience/models/state/transition/implementations/state_transition.py:396`
- `StateTransitionPerturbationModel.predict_step` 的源码返回分支包括 `output_dict`。`src/onescience/models/state/transition/implementations/state_transition.py:764`

# shape_transformations

输入 token 轴在嵌入阶段汇总。转移预测按表达特征空间组织输出。

- `StateEmbeddingModel.forward` 中 `counts` 取 `counts.unsqueeze(-1)`，`count_emb` 取 `torch.cat((count_emb, dataset_count_emb), dim=1)`。`src/onescience/models/state/embedding/model.py:283`
- `StateTransitionPerturbationModel.forward` 中 `pert` 取 `batch['pert_emb'].reshape(-1, self.cell_sentence_len, self.pert_dim)`，`basal` 取 `batch['ctrl_cell_emb'].reshape(-1, self.cell_sentence_len, self.input_dim)`，`pert` 取 `batch['pert_emb'].reshape(1, -1, self.pert_dim)`，`basal` 取 `batch['ctrl_cell_emb'].reshape(1, -1, self.input_dim)`，`batch_indices` 取 `batch_indices.reshape(-1, self.cell_sentence_len)`。`src/onescience/models/state/transition/implementations/state_transition.py:396`

# key_dependencies

相关源码可见外部导入 `anndata`、`geomloss`、`lightning`、`numpy`、`omegaconf`、`torch`。

OneScience 内部导入包括 `onescience.modules.loss`、`onescience.modules.transformer`、`onescience.utils.state`。

# common_modification_points

更改输出基因空间或对照分组时先验证模型字典和评估对齐。

- `StateEmbeddingModel.forward` 调用的对象成员包括 `encoder`、`count_encoder`、`bin_encoder`、`transformer_encoder`、`decoder`。`src/onescience/models/state/embedding/model.py:283`
- `StateTransitionPerturbationModel.forward` 调用的对象成员包括 `encode_perturbation`、`encode_basal_expression`、`batch_encoder`、`batch_token.expand`、`confidence_token.append_confidence_token`、`transformer_backbone`、`confidence_token.extract_confidence_prediction`、`project_out`、`final_down_then_up`。`src/onescience/models/state/transition/implementations/state_transition.py:396`
- `StateTransitionPerturbationModel.predict_step` 调用的对象成员包括 `forward`、`gene_decoder`。`src/onescience/models/state/transition/implementations/state_transition.py:764`

# implementation_risks

状态嵌入与响应预测各有输入配置。对照细胞、表达特征空间和分组依据须配套。

- `StateTransitionPerturbationModel` 构造阶段条件 `self.batch_predictor_num_classes is None` 成立时抛出 `ValueError`。`src/onescience/models/state/transition/implementations/state_transition.py:99`
- `StateTransitionPerturbationModel` 构造阶段条件 `self.batch_token_num_classes is None` 成立时抛出 `ValueError`。`src/onescience/models/state/transition/implementations/state_transition.py:99`
- `StateTransitionPerturbationModel` 构造阶段条件 `gene_names is None` 成立时抛出 `ValueError`。`src/onescience/models/state/transition/implementations/state_transition.py:99`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.models.state-models`。

- `src/onescience/models/state/embedding/model.py`
- `src/onescience/models/state/transition/implementations/state_transition.py`

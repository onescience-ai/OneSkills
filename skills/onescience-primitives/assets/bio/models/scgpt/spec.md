# architecture_overview

单细胞模型将基因 token 与表达值嵌入在 Transformer 中融合，分普通、多组学和表达生成接口。

`TransformerModel` 的成员中，`encoder` 对应 `GeneEncoder`、`value_encoder` 对应 `ContinuousValueEncoder`、`value_encoder` 对应 `CategoryValueEncoder`、`value_encoder` 对应 `nn.Identity`、`batch_encoder` 对应 `BatchLabelEncoder`。`src/onescience/models/scgpt/model.py:21`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `TransformerModel` 的构造或函数参数包括 `d_model`、`nlayers`、`nlayers_cls=3`、`dropout=0.5`、`domain_spec_batchnorm=False`、`n_input_bins=None`、`pre_norm=False`、`ntoken`、`nhead`。`src/onescience/models/scgpt/model.py:21`
- `MultiOmicTransformerModel` 的构造或函数参数包括 `d_model`、`nlayers`、`nlayers_cls=3`、`dropout=0.5`、`domain_spec_batchnorm=False`、`n_input_bins=None`、`pre_norm=False`、`ntoken`、`nhead`。`src/onescience/models/scgpt/multiomic_model.py:21`
- `TransformerGenerator` 的构造或函数参数包括 `d_model`、`nlayers`、`nlayers_cls`、`dropout=0.5`、`domain_spec_batchnorm=False`、`n_input_bins=0`、`decoder_activation=None`、`pre_norm=False`、`ntoken`。`src/onescience/models/scgpt/generation_model.py:27`
- `load_model_and_vocab` 的构造或函数参数包括 `model_dir`、`dropout=None`、`n_cls=None`、`device=None`、`use_fast_transformer=False`、`do_mvc=None`、`strict=False`、`load_weights=True`、`progress=None`。`src/onescience/models/scgpt/loading.py:37`

# architecture_structure

基因 ID 与表达嵌入进入 Transformer，上层使用表达、细胞表征或任务头。

- `TransformerModel` 的构造成员包括 `encoder`（`GeneEncoder`）、`value_encoder`（`ContinuousValueEncoder`）、`value_encoder`（`CategoryValueEncoder`）、`value_encoder`（`nn.Identity`）、`batch_encoder`（`BatchLabelEncoder`）、`dsbn`（`DomainSpecificBatchNorm1d`）、`bn`（`nn.BatchNorm1d`）。`src/onescience/models/scgpt/model.py:21`
- `MultiOmicTransformerModel` 的构造成员包括 `encoder`（`GeneEncoder`）、`value_encoder`（`ContinuousValueEncoder`）、`value_encoder`（`CategoryValueEncoder`）、`value_encoder`（`nn.Identity`）、`batch_encoder`（`BatchLabelEncoder`）、`mod_encoder`（`BatchLabelEncoder`）、`dsbn`（`DomainSpecificBatchNorm1d`）。`src/onescience/models/scgpt/multiomic_model.py:21`
- `TransformerGenerator` 的构造成员包括 `encoder`（`GeneEncoder`）、`value_encoder`（`ContinuousValueEncoder`）、`pert_encoder`（`nn.Embedding`）、`transformer_encoder`（`FastTransformerEncoderWrapper`）、`transformer_encoder`（`TransformerEncoder`）、`decoder`（`AffineExprDecoder`）、`cls_decoder`（`ClsDecoder`）。`src/onescience/models/scgpt/generation_model.py:27`

# input_schema

配套基因 ID、表达值、padding mask，以及所用模型头需要的批次或模态信息。

- `TransformerModel.generate` 的形参包括 `cell_emb`、`src`、`values`、`src_key_padding_mask`、`gen_iters`、`batch_labels`。`src/onescience/models/scgpt/model.py:227`
- `TransformerModel.forward` 的形参包括 `src`、`values`、`src_key_padding_mask`、`batch_labels`、`CLS`、`CCE`、`MVC`、`ECS`、`do_sample`。`src/onescience/models/scgpt/model.py:307`
- `MultiOmicTransformerModel.generate` 的形参包括 `cell_emb`、`src`、`values`、`src_key_padding_mask`、`gen_iters`、`batch_labels`。`src/onescience/models/scgpt/multiomic_model.py:237`
- `MultiOmicTransformerModel.forward` 的形参包括 `src`、`values`、`src_key_padding_mask`、`batch_labels`、`CLS`、`CCE`、`MVC`、`ECS`、`do_sample`、`mod_types`。`src/onescience/models/scgpt/multiomic_model.py:317`
- `TransformerGenerator.forward` 的形参包括 `src`、`values`、`input_pert_flags`、`src_key_padding_mask`、`CLS`、`CCE`、`MVC`、`ECS`、`do_sample`。`src/onescience/models/scgpt/generation_model.py:172`
- `load_model_and_vocab` 的形参包括 `model_dir`、`n_cls`、`device`、`use_fast_transformer`、`dropout`、`do_mvc`、`strict`、`load_weights`、`progress`。`src/onescience/models/scgpt/loading.py:37`

# output_schema

按普通、多组学或生成入口返回表达、细胞表征或任务头结果。

- `TransformerModel.generate` 的源码返回分支包括 `output`。`src/onescience/models/scgpt/model.py:227`
- `TransformerModel.forward` 的源码返回分支包括 `output`。`src/onescience/models/scgpt/model.py:307`
- `MultiOmicTransformerModel.generate` 的源码返回分支包括 `output`。`src/onescience/models/scgpt/multiomic_model.py:237`
- `MultiOmicTransformerModel.forward` 的源码返回分支包括 `output`。`src/onescience/models/scgpt/multiomic_model.py:317`
- `TransformerGenerator.forward` 的源码返回分支包括 `output`。`src/onescience/models/scgpt/generation_model.py:172`
- `load_model_and_vocab` 的源码返回分支包括 元组 `(model, vocab, config)`。`src/onescience/models/scgpt/loading.py:37`

# shape_transformations

token 级表征保留基因序列轴，细胞级预测按配置进行池化或选取相应表示。

- `TransformerModel.generate` 中 `values` 取 `values.unsqueeze(2)`，`total_embs` 取 `self.dsbn(total_embs.permute(0, 2, 1), batch_label).permute(0, 2, 1)`，`total_embs` 取 `self.bn(total_embs.permute(0, 2, 1)).permute(0, 2, 1)`。`src/onescience/models/scgpt/model.py:227`
- `TransformerModel.forward` 中 `cell1` 取 `torch.cat(cls1_list, dim=0)`，`cell2` 取 `torch.cat(cls2_list, dim=0)`。`src/onescience/models/scgpt/model.py:307`
- `MultiOmicTransformerModel.generate` 中 `values` 取 `values.unsqueeze(2)`，`total_embs` 取 `self.dsbn(total_embs.permute(0, 2, 1), batch_label).permute(0, 2, 1)`，`total_embs` 取 `self.bn(total_embs.permute(0, 2, 1)).permute(0, 2, 1)`。`src/onescience/models/scgpt/multiomic_model.py:237`
- `MultiOmicTransformerModel.forward` 中 `cat_0` 取 `batch_emb.unsqueeze(1).repeat(1, transformer_output.shape[1], 1)`，`cell1` 取 `torch.cat(cls1_list, dim=0)`，`cell2` 取 `torch.cat(cls2_list, dim=0)`，`cat_2` 取 `batch_emb.unsqueeze(1).repeat(1, transformer_output.shape[1], 1)`。`src/onescience/models/scgpt/multiomic_model.py:317`

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`、`tqdm`。

OneScience 内部导入包括 `onescience.datapipes.scgpt`、`onescience.utils.scgpt`。

# common_modification_points

更换模态、任务头或输入值编码时同时核对已有权重、词表和输入值预处理。

- `TransformerModel.generate` 调用的对象成员包括 `_check_batch_labels`、`encoder`、`value_encoder`、`dsbn`、`bn`、`transformer_encoder`、`batch_encoder`、`decoder`。`src/onescience/models/scgpt/model.py:227`
- `TransformerModel.forward` 调用的对象成员包括 `_encode`、`batch_encoder`、`decoder`、`_get_cell_emb_from_layer`、`cls_decoder`、`sim`、`creterion_cce`、`mvc_decoder`、`grad_reverse_discriminator`。`src/onescience/models/scgpt/model.py:307`
- `MultiOmicTransformerModel.generate` 调用的对象成员包括 `_check_batch_labels`、`encoder`、`value_encoder`、`dsbn`、`bn`、`transformer_encoder`、`batch_encoder`、`decoder`。`src/onescience/models/scgpt/multiomic_model.py:237`

# implementation_risks

词表、表达预处理、padding、批次标签和模型目录须配套。按任务核对结果字段。

- `TransformerModel` 构造阶段条件 `self.input_emb_style not in ['category', 'continuous', 'scaling']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/model.py:21`
- `TransformerModel` 构造阶段条件 `cell_emb_style not in ['cls', 'avg-pool', 'w-pool']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/model.py:21`
- `TransformerModel` 构造阶段断言 `n_input_bins > 0`。`src/onescience/models/scgpt/model.py:21`
- `MultiOmicTransformerModel` 构造阶段条件 `self.input_emb_style not in ['category', 'continuous', 'scaling']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/multiomic_model.py:21`
- `MultiOmicTransformerModel` 构造阶段条件 `cell_emb_style not in ['cls', 'avg-pool', 'w-pool']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/multiomic_model.py:21`
- `MultiOmicTransformerModel` 构造阶段断言 `n_input_bins > 0`。`src/onescience/models/scgpt/multiomic_model.py:21`
- `TransformerGenerator` 构造阶段条件 `cell_emb_style not in ['cls', 'avg-pool', 'w-pool']` 成立时抛出 `ValueError`。`src/onescience/models/scgpt/generation_model.py:27`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.models.scgpt`。

- `src/onescience/models/scgpt/model.py`
- `src/onescience/models/scgpt/multiomic_model.py`
- `src/onescience/models/scgpt/generation_model.py`
- `src/onescience/models/scgpt/loading.py`

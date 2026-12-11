# architecture_overview

CFDBench 提供直接回归和自回归两类流场基线，覆盖 FFN、DeepONet、CNN 和 U-Net 路线。

`DeepONet` 的成员中，`branch_net` 对应 `Ffn`、`fc_trunk_t` 对应 `nn.Linear`、`fc_trunk_xy` 对应 `nn.Linear`、`trunk_net` 对应 `Ffn`、`bias` 对应 `nn.Parameter`。`src/onescience/models/cfdbench/deeponet.py:13`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `DeepONet` 的构造或函数参数包括 `branch_dim`、`trunk_dim`、`branch_depth=4`、`trunk_depth=3`、`width=100`、`act_norm=False`、`loss_fn`、`num_label_samples=1000`、`act_name='relu'`。`src/onescience/models/cfdbench/deeponet.py:13`
- `AutoDeepONet` 的构造或函数参数包括 `branch_dim`、`trunk_dim`、`branch_depth=4`、`trunk_depth=4`、`width=100`、`act_norm=False`、`loss_fn`、`num_label_samples=1000`、`act_name='relu'`。`src/onescience/models/cfdbench/auto_deeponet.py:19`
- `AutoDeepONetCnn` 的构造或函数参数包括 `query_dim`、`width=100`、`trunk_depth=4`、`act_norm=False`、`in_chan`、`loss_fn`、`height=100`、`num_case_params=5`、`act_name='relu'`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:42`
- `AutoEDeepONet` 的构造或函数参数包括 `dim_branch1`、`dim_branch2`、`trunk_dim`、`branch_depth=4`、`trunk_depth=4`、`width=100`、`act_norm=False`、`loss_fn`、`num_label_samples=1000`。`src/onescience/models/cfdbench/auto_edeeponet.py:13`
- `Ffn` 的构造或函数参数包括 `dims`、`act_fn`、`act_on_output=False`。`src/onescience/models/cfdbench/ffn.py:12`

# architecture_structure

直接分支把工况及查询转为预测。自回归分支将历史场编码为下一步预测。

- `DeepONet` 的构造成员包括 `branch_net`（`Ffn`）、`fc_trunk_t`（`nn.Linear`）、`fc_trunk_xy`（`nn.Linear`）、`trunk_net`（`Ffn`）、`bias`（`nn.Parameter`）。`src/onescience/models/cfdbench/deeponet.py:13`
- `AutoDeepONet` 的构造成员包括 `branch_net`（`Ffn`）、`trunk_net`（`Ffn`）、`bias`（`nn.Parameter`）。`src/onescience/models/cfdbench/auto_deeponet.py:19`
- `AutoDeepONetCnn` 的构造成员包括 `branch_net`（`CnnBranch`）、`trunk_net`（`Ffn`）、`out_ffn`（`Ffn`）、`bias`（`nn.Parameter`）。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:42`
- `AutoEDeepONet` 的构造成员包括 `branch1`（`Ffn`）、`branch2`（`Ffn`）、`trunk_net`（`Ffn`）、`bias`（`nn.Parameter`）。`src/onescience/models/cfdbench/auto_edeeponet.py:13`
- `Ffn` 的构造成员包括 `layers`（`nn.Sequential`）。`src/onescience/models/cfdbench/ffn.py:12`

# input_schema

依模型提供几何、参数、坐标及可选历史场，自回归变体还需时间输入。

- `DeepONet.forward` 的形参包括 `case_params`、`t`、`label`、`query_idxs`。`src/onescience/models/cfdbench/deeponet.py:153`
- `AutoDeepONet.forward` 的形参包括 `inputs`、`case_params`、`label`、`mask`、`query_idxs`。`src/onescience/models/cfdbench/auto_deeponet.py:76`
- `AutoDeepONet.generate` 的形参包括 `inputs`、`case_params`、`mask`。`src/onescience/models/cfdbench/auto_deeponet.py:149`
- `AutoDeepONetCnn.forward` 的形参包括 `inputs`、`case_params`、`label`、`mask`、`query_idxs`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:102`
- `AutoDeepONetCnn.generate` 的形参包括 `inputs`、`case_params`、`mask`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:186`
- `AutoEDeepONet.forward` 的形参包括 `inputs`、`case_params`、`label`、`mask`、`query_idxs`。`src/onescience/models/cfdbench/auto_edeeponet.py:66`
- `AutoEDeepONet.generate` 的形参包括 `inputs`、`case_params`、`mask`。`src/onescience/models/cfdbench/auto_edeeponet.py:127`
- `Ffn.forward` 的形参包括 `x`。`src/onescience/models/cfdbench/ffn.py:33`
- `AutoFfn.forward` 的形参包括 `inputs`、`case_params`、`label`、`mask`、`query_idxs`。`src/onescience/models/cfdbench/auto_ffn.py:54`

# output_schema

直接模型估计目标流场，自回归模型预测后续状态。

- `DeepONet.forward` 的源码返回分支包括 `dict(preds=preds, loss=loss)`、`dict(preds=preds)`。`src/onescience/models/cfdbench/deeponet.py:153`
- `AutoDeepONet.forward` 的源码返回分支包括 `dict(preds=preds, loss=loss)`、`dict(preds=preds)`。`src/onescience/models/cfdbench/auto_deeponet.py:76`
- `AutoDeepONet.generate` 的源码返回分支包括 `preds`。`src/onescience/models/cfdbench/auto_deeponet.py:149`
- `AutoDeepONetCnn.forward` 的源码返回分支包括 `dict(preds=preds, loss=loss)`、`dict(preds=preds)`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:102`
- `AutoDeepONetCnn.generate` 的源码返回分支包括 `preds`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:186`
- `AutoEDeepONet.forward` 的源码返回分支包括 `dict(preds=preds, loss=loss)`、`dict(preds=preds)`。`src/onescience/models/cfdbench/auto_edeeponet.py:66`
- `AutoEDeepONet.generate` 的源码返回分支包括 `preds`。`src/onescience/models/cfdbench/auto_edeeponet.py:127`
- `Ffn.forward` 的源码返回分支包括 `x`。`src/onescience/models/cfdbench/ffn.py:33`
- `AutoFfn.forward` 的源码返回分支包括 `dict(preds=preds, loss=loss)`、`dict(preds=preds)`。`src/onescience/models/cfdbench/auto_ffn.py:54`

# shape_transformations

DeepONet 路线使用查询坐标，网格基线通过卷积组织特征。返回形状按选定基线校验。

- `DeepONet.forward` 中 `x_trunk_t` 取 `x_trunk_t.unsqueeze(1)`，`x_trunk_xy` 取 `x_trunk_xy.unsqueeze(0)`，`case_params` 取 `case_params.unsqueeze(1)`。`src/onescience/models/cfdbench/deeponet.py:153`
- `AutoDeepONet.forward` 中 `flat_inputs` 取 `inputs.view(batch_size, -1)`，`flat_inputs` 取 `torch.cat([flat_inputs, case_params], dim=1)`，`x_trunk` 取 `x_trunk.unsqueeze(0)`，`x_branch` 取 `x_branch.unsqueeze(1)`，`preds` 取 `preds.view(-1, 1, height, width)`。`src/onescience/models/cfdbench/auto_deeponet.py:76`
- `AutoDeepONet.generate` 中 `inputs` 取 `inputs.unsqueeze(0)`，`preds` 取 `preds.view(-1, 1, height, width)`。`src/onescience/models/cfdbench/auto_deeponet.py:149`
- `AutoDeepONetCnn.forward` 中 `mask` 取 `mask.unsqueeze(1)`，`inputs` 取 `torch.cat([inputs, mask], dim=1)`，`case_params` 取 `case_params.unsqueeze(-1).unsqueeze(-1)`，`case_params` 取 `case_params.expand(-1, -1, inputs.shape[-2], inputs.shape[-1])`，`inputs` 取 `torch.cat([inputs, case_params], dim=1)`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:102`
- `AutoDeepONetCnn.generate` 中 `inputs` 取 `inputs.unsqueeze(0)`，`case_params` 取 `case_params.unsqueeze(0)`，`mask` 取 `mask.unsqueeze(0)`，`preds` 取 `preds.view(-1, 1, height, width)`。`src/onescience/models/cfdbench/auto_deeponet_cnn.py:186`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.decoder`、`onescience.modules.encoder`、`onescience.modules.head`。

# common_modification_points

要改变预测步长先调整历史组织和反馈路径。改变空间查询方式时校对对应模型的坐标或网格输入。

- `DeepONet.forward` 调用的对象成员包括 `fc_trunk_t`、`fc_trunk_xy`、`branch_net`、`trunk_net`、`loss_fn`。`src/onescience/models/cfdbench/deeponet.py:153`
- `AutoDeepONet.forward` 调用的对象成员包括 `branch_net`、`trunk_net`、`loss_fn`。`src/onescience/models/cfdbench/auto_deeponet.py:76`
- `AutoDeepONet.generate` 调用的对象成员包括 `forward`。`src/onescience/models/cfdbench/auto_deeponet.py:149`

# implementation_risks

直接预测和自回归模型采用不同输入组织。用同一工况、变量顺序、归一化和 rollout 步数比较。

- `DeepONet.forward` 断言 `label is not None`。`src/onescience/models/cfdbench/deeponet.py:153`
- `DeepONet.forward` 断言 `preds.shape == labels.shape`。`src/onescience/models/cfdbench/deeponet.py:153`
- `AutoEDeepONet.forward` 断言 `preds.shape == labels.shape`。`src/onescience/models/cfdbench/auto_edeeponet.py:66`
- `UNet` 构造阶段断言 `insert_case_params_at in ['hidden', 'input']`。`src/onescience/models/cfdbench/unet.py:11`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.cfdbench`。

- `src/onescience/models/cfdbench/deeponet.py`
- `src/onescience/models/cfdbench/auto_deeponet.py`
- `src/onescience/models/cfdbench/auto_deeponet_cnn.py`
- `src/onescience/models/cfdbench/auto_edeeponet.py`
- `src/onescience/models/cfdbench/ffn.py`
- `src/onescience/models/cfdbench/auto_ffn.py`
- `src/onescience/models/cfdbench/unet.py`

# architecture_overview

NequIP 用等变消息传递构建原子图势，模型构建器、图字段与能量派生输出分层。

针对原子图上的等变势预测，按训练权重选择构建器或部署入口。模型参数与图字段需要配套。

# parameter_scale

构建器规定图截断、消息传递深度和等变特征宽度。

- `NequIPGNNModel` 的构造或函数参数包括 `num_layers=4`、`num_features=32`、`type_embed_num_features=None`、`radial_mlp_depth=1`、`radial_mlp_width=128`、`l_max=1`、`parity=True`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `FullNequIPGNNModel` 的构造或函数参数包括 `radial_mlp_depth`、`radial_mlp_width`、`feature_irreps_hidden`、`irreps_edge_sh`、`type_embed_num_features`、`categorical_graph_field_embed=None`、`readout_mlp_hidden_layers_depth=0`、`readout_mlp_hidden_layers_width=None`、`per_edge_type_cutoff=None`。`src/onescience/models/nequip/model/nequip_models.py:214`

# architecture_structure

原子类型嵌入与等变图层更新局部表示，能量读出及导数模块按配置产生结构量。

# input_schema

模型配置及包含物种、位置、边和周期字段的原子图。

- `NequIPGNNModel` 的形参包括 `num_layers`、`l_max`、`parity`、`num_features`、`type_embed_num_features`、`radial_mlp_depth`、`radial_mlp_width`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `FullNequIPGNNModel` 的形参包括 `r_max`、`type_names`、`radial_mlp_depth`、`radial_mlp_width`、`feature_irreps_hidden`、`irreps_edge_sh`、`type_embed_num_features`、`categorical_graph_field_embed`、`readout_mlp_hidden_layers_depth`、`readout_mlp_hidden_layers_width`。`src/onescience/models/nequip/model/nequip_models.py:214`

# output_schema

由模型头及导数输出模块确定的能量、力或应力。

- `NequIPGNNModel` 的源码返回分支包括 `model`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `FullNequIPGNNModel` 的源码返回分支包括 `ForceStressOutput(energy_model, do_derivatives)`。`src/onescience/models/nequip/model/nequip_models.py:214`
- `get_package_data` 的源码返回分支包括 `data`。`src/onescience/models/nequip/package_config.py:1`

# shape_transformations

邻接边附带周期信息，节点结果规约到结构，力保留原子轴。

# key_dependencies

相关源码可见外部导入 `e3nn`。

OneScience 内部导入包括 `onescience.datapipes.materials`、`onescience.models.nequip`。

# common_modification_points

更改截断或种类编码时先更新图预处理。更换部署后端时对比同一权重的原生入口输出。

先核对物种映射和截断，按部署或普通权重入口恢复，再检查周期结构上的单次输出。

# implementation_risks

区分模型 YAML 配置、普通权重和部署产物。核对类型映射、截断、PBC 和单位。

- `NequIPGNNModel` 断言 `num_layers > 0`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `NequIPGNNModel` 断言 `len(num_features) == l_max + 1`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `FullNequIPGNNModel` 断言 `all((tn.isalnum() for tn in type_names))`。`src/onescience/models/nequip/model/nequip_models.py:214`
- `FullNequIPGNNModel` 断言 `not learnable_shift or (convnet_sc or convnet_resnet)`。`src/onescience/models/nequip/model/nequip_models.py:214`
- `FullNequIPGNNModel` 断言 `len(radial_mlp_depth) == len(radial_mlp_width) == len(feature_irreps_hidden)`。`src/onescience/models/nequip/model/nequip_models.py:214`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.nequip`。

- `src/onescience/models/nequip/model/nequip_models.py`
- `src/onescience/models/nequip/model/__init__.py`
- `src/onescience/models/nequip/package_config.py`

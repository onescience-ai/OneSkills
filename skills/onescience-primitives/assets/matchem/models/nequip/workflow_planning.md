# description

NequIP 用等变消息传递构建原子图势，模型构建器、图字段与能量派生输出分层。

# when_to_use

针对原子图上的等变势预测，按训练权重选择构建器或部署入口。模型参数与图字段需要配套。

# inputs

模型配置及包含物种、位置、边和周期字段的原子图。

`NequIPGNNModel` 的形参包括 `num_layers`、`l_max`、`parity`、`num_features`、`type_embed_num_features`、`radial_mlp_depth`、`radial_mlp_width`。`src/onescience/models/nequip/model/nequip_models.py:117`

# outputs

由模型头及导数输出模块确定的能量、力或应力。

`NequIPGNNModel` 的源码返回分支包括 `model`。`src/onescience/models/nequip/model/nequip_models.py:117`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先核对物种映射和截断，按部署或普通权重入口恢复，再检查周期结构上的单次输出。
3. 先在小周期构型检查图边和元素类型，然后比较每结构能量及每原子力，按请求核对衍生键。

# constraints

区分模型 YAML 配置、普通权重和部署产物。核对类型映射、截断、PBC 和单位。

- `NequIPGNNModel` 断言 `num_layers > 0`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `NequIPGNNModel` 断言 `len(num_features) == l_max + 1`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `FullNequIPGNNModel` 断言 `all((tn.isalnum() for tn in type_names))`。`src/onescience/models/nequip/model/nequip_models.py:214`

# next_phase_recommendation

更改截断或种类编码时先更新图预处理。更换部署后端时对比同一权重的原生入口输出。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`NequIPGNNModel` 的形参包括 `num_layers`、`l_max`、`parity`、`num_features`、`type_embed_num_features`、`radial_mlp_depth`、`radial_mlp_width`。`src/onescience/models/nequip/model/nequip_models.py:117`

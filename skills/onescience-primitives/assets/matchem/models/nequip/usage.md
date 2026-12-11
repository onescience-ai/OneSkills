# launch

配套推理脚本根据检查点或部署产物恢复 NequIP。调用前核对原子类型、图截断及周期边，构建 API 可用来检查各配置参数。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.nequip.model.nequip_models import NequIPGNNModel
from onescience.models.nequip.model.nequip_models import FullNequIPGNNModel

print("onescience.models.nequip.model.nequip_models.NequIPGNNModel", inspect.signature(NequIPGNNModel))
print("onescience.models.nequip.model.nequip_models.FullNequIPGNNModel", inspect.signature(FullNequIPGNNModel))
PY
```

查看单结构及数据集两种分支。小规模检查使用 --single-structure 并选择匹配的权重选项。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/nequip
python inference/single_point.py --help
```

# input_schema

图数据需和配置的化学类型、位置、边索引、周期位移及 cutoff 一致。ASE 入口还需结构晶胞和周期标记。

# runtime_interfaces

NequIPGNNModel/FullNequIPGNNModel 用于构造原生模型，实际单点脚本根据指定权重类型走加载入口并读出可用物理量。

- `models.nequip.model.nequip_models.NequIPGNNModel` 的调用边界为 `num_layers`、`l_max`、`parity`、`num_features`、`type_embed_num_features`、`radial_mlp_depth`、`radial_mlp_width`。`src/onescience/models/nequip/model/nequip_models.py:117`
- `models.nequip.model.nequip_models.FullNequIPGNNModel` 的调用边界为 `r_max`、`type_names`、`radial_mlp_depth`、`radial_mlp_width`、`feature_irreps_hidden`、`irreps_edge_sh`、`type_embed_num_features`、`categorical_graph_field_embed` 等项。`src/onescience/models/nequip/model/nequip_models.py:214`

# main_functions

等变图层更新节点表示，结构能量由原子贡献规约，力和应力由选定输出模块生成。

# execution_resources

依赖匹配版本的 PyTorch、e3nn、NequIP 配置及检查点。部署文件和训练文件选用各自加载模式。

# operation_limits

不能用不同类型映射直接迁移权重。数据集推理与单结构入口分别确认，保留能量和导数量纲。

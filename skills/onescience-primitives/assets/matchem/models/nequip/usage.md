# launch

**训练入口**：在包含完整 `config.yaml` 的工作目录运行 `python -m onescience.utils.nequip.cli.train`。该模块通过 Hydra 读取当前目录的配置。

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

# input_schema

**训练配置边界**：包内 CLI 没有通用的完整默认配置。`ckpt_path` 缺省为 `null`，表示不从训练检查点恢复。以下仅为已有配置的单轮试跑覆盖值，保留原有 `data`、`trainer`、`training_module` 定义；训练要求 `training_module` 中包含 `model`、`loss` 和 `val_metrics`。

```yaml
run: [train]
ckpt_path: null
trainer:
  max_epochs: 1
```

不要用上述片段替换整个配置文件。模型的元素映射、数据标签与截断半径必须与任务匹配。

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

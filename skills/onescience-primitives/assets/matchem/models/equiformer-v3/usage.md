# launch

模型通过原子图做等变预测。普通模型和 DeNS 分支各自对应配置与权重，原子类型、邻域、周期位移和输出头在调用前配套准备。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.equiformer_v3.equiformer_v3 import EquiformerV3_OC
from onescience.models.equiformer_v3.equiformer_v3_dens import EquiformerV3DeNS_OC

print("onescience.models.equiformer_v3.equiformer_v3.EquiformerV3_OC", inspect.signature(EquiformerV3_OC))
print("onescience.models.equiformer_v3.equiformer_v3.EquiformerV3_OC.forward", inspect.signature(EquiformerV3_OC.forward))
print("onescience.models.equiformer_v3.equiformer_v3_dens.EquiformerV3DeNS_OC", inspect.signature(EquiformerV3DeNS_OC))
PY
```

先检查权重和运行模式。单结构测试使用 --single-structure，避免误走默认数据集流。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/equiformer_v3
python inference/single_point.py --help
```

# input_schema

原子图需保留元素、位置、相对边方向以及周期偏移、晶胞等几何信息。DeNS 输入还取决于所选降噪任务。

# runtime_interfaces

EquiformerV3_OC 和 EquiformerV3DeNS_OC 的构造配置及输出头分别使用。forward 给出对应任务配置的结构预测字段。

- `models.equiformer_v3.equiformer_v3.EquiformerV3_OC` 的调用边界为 `forward(self, data)`。`src/onescience/models/equiformer_v3/equiformer_v3.py:51`
- `models.equiformer_v3.equiformer_v3_dens.EquiformerV3DeNS_OC` 的调用边界为 `use_pbc`、`use_pbc_single`、`otf_graph`、`regress_forces`、`regress_stress`、`direct_prediction`、`max_neighbors`、`max_radius` 等项。`src/onescience/models/equiformer_v3/equiformer_v3_dens.py:27`

# main_functions

邻域方向经球谐和边旋转进入等变图注意力。普通与 DeNS 输出路径由上层任务头和模式控制。

# execution_resources

使用配套 PyTorch、等变后端和构图环境。图边数、表示阶数和邻域 cutoff 支配中间表示内存。

# operation_limits

修改 cutoff 后先重建图。球谐阶数或权重结构变化后重新校验旋转与周期等价输入，按任务读取 DeNS 输出。

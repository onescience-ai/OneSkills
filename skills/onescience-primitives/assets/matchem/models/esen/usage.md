# launch

先构造等变骨干，再按能量、力和应力的需求连接读出头。运行时需要原子图和权重配置，梯度型与独立力头使用各自的判断方式。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.esen.esen import eSEN_Backbone
from onescience.models.esen.esen import MLP_EFS_Head
from onescience.models.esen.esen import Linear_Force_Head

print("onescience.models.esen.esen.eSEN_Backbone", inspect.signature(eSEN_Backbone))
print("onescience.models.esen.esen.eSEN_Backbone.forward", inspect.signature(eSEN_Backbone.forward))
print("onescience.models.esen.esen.MLP_EFS_Head", inspect.signature(MLP_EFS_Head))
print("onescience.models.esen.esen.MLP_EFS_Head.forward", inspect.signature(MLP_EFS_Head.forward))
print("onescience.models.esen.esen.Linear_Force_Head", inspect.signature(Linear_Force_Head))
print("onescience.models.esen.esen.Linear_Force_Head.forward", inspect.signature(Linear_Force_Head.forward))
PY
```

用 --checkpoint 和 --input 指定预训练权重、ASE 可读结构。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/esen
python inference/single_point.py --help
```

# input_schema

原子位置、种类、邻域和周期位移构成骨干输入。读出头要使用同一骨干维和图归属。

# runtime_interfaces

eSEN_Backbone 输出表示，MLP_EFS_Head 处理联合能量力应力，Linear_Force_Head 采用独立力头。与 DeNS 配置分开。

- `models.esen.esen.eSEN_Backbone` 的调用边界为 `forward(self, data_dict)`。`src/onescience/models/esen/esen.py:42`
- `models.esen.esen.MLP_EFS_Head` 的调用边界为 `forward(self, data, emb: dict[str, torch.Tensor])`。`src/onescience/models/esen/esen.py:403`
- `models.esen.esen.Linear_Force_Head` 的调用边界为 `forward(self, data_dict, emb: dict[str, torch.Tensor])`。`src/onescience/models/esen/esen.py:505`

# main_functions

骨干更新 SO(3) 表征；能量头按结构聚合，导数型读出沿位置或形变获得相应物理量。

# execution_resources

依赖 PyTorch、图与等变层及所用任务运行环境。梯度型力验证需保留位置梯度，GPU/DCU 依赖与 PyTorch 构建一致。

# operation_limits

不能把直接力读出按保守力解释。小结构验收分别核对能量单位、每原子力及压力或应力约定。

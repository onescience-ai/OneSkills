# launch

TACE 按 Cartesian、e3nn 或其他后端分别构造表示与基。运行前由模型的后端配置提供布局、截断和化学物种输入。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.tace.cart.representation import Representation as Representation_1
from onescience.modules.layer.tace.e3nn.representation import Representation as Representation_2
from onescience.modules.layer.tace.radial import RadialBasis

print("onescience.modules.layer.tace.cart.representation.Representation", inspect.signature(Representation_1))
print("onescience.modules.layer.tace.cart.representation.Representation.forward", inspect.signature(Representation_1.forward))
print("onescience.modules.layer.tace.e3nn.representation.Representation", inspect.signature(Representation_2))
print("onescience.modules.layer.tace.e3nn.representation.Representation.forward", inspect.signature(Representation_2.forward))
print("onescience.modules.layer.tace.radial.RadialBasis", inspect.signature(RadialBasis))
print("onescience.modules.layer.tace.radial.RadialBasis.forward", inspect.signature(RadialBasis.forward))
PY
```

# input_schema

表示、边几何、截断和目标属性由 TACE 主模型提供。Cartesian、e3nn、Equinox 分支分别定义张量基和布局。

# runtime_interfaces

Representation 和后端子层按本分支构造。Tensor 读出、径向层、张量积等按其原生返回字段消费。

- `modules.layer.tace.cart.representation.Representation` 的调用边界为 `forward(self, data: Dict[str, torch.Tensor], graph)`。`src/onescience/modules/layer/tace/cart/representation.py:24`
- `modules.layer.tace.e3nn.representation.Representation` 的调用边界为 `forward(self, data: Dict[str, torch.Tensor], graph)`。`src/onescience/modules/layer/tace/e3nn/representation.py:30`
- `modules.layer.tace.radial.RadialBasis` 的调用边界为 `forward(self, edge_length: torch.Tensor, node_attrs: torch.Tensor, edge_index: torch.Tensor, atomic_numbers: torch.Tensor)`。`src/onescience/modules/layer/tace/radial.py:828`

# main_functions

等变层组织节点及边的多阶表示，径向基提供距离编码，读出汇总所需结构属性。

# execution_resources

需匹配 PyTorch、e3nn 或相应后端及检查点；高阶表示、邻居数及可选长程项提高内存。

# operation_limits

不得根据同名维度混用跨后端权重。验证小结构在旋转或平移等价输入下的结果，并检查读出单位。

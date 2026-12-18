# launch


入口由空间维数确定。网络消费时空坐标，构造初边值、配点及可微坐标的步骤在方程样例中完成。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.pinnsformer.pinnsformer import PINNsformer1D
from onescience.models.pinnsformer.pinnsformer import PINNsformer2D
from onescience.models.pinnsformer.pinn import PINNs1D

print("onescience.models.pinnsformer.pinnsformer.PINNsformer1D", inspect.signature(PINNsformer1D))
print("onescience.models.pinnsformer.pinnsformer.PINNsformer1D.forward", inspect.signature(PINNsformer1D.forward))
print("onescience.models.pinnsformer.pinnsformer.PINNsformer2D", inspect.signature(PINNsformer2D))
print("onescience.models.pinnsformer.pinnsformer.PINNsformer2D.forward", inspect.signature(PINNsformer2D.forward))
print("onescience.models.pinnsformer.pinn.PINNs1D", inspect.signature(PINNs1D))
print("onescience.models.pinnsformer.pinn.PINNs1D.forward", inspect.signature(PINNs1D.forward))
PY
```

# input_schema

PINNsformer1D.forward(x,t) 与 PINNsformer2D.forward(x,y,t) 使用各自的坐标序列。需要 PDE 导数时坐标须在计算图中。

# runtime_interfaces

模型读入坐标并返回所选物理场。方程实例构造初边值及内部配点，训练逻辑据此计算数据项和残差项。

- `models.pinnsformer.pinnsformer.PINNsformer1D` 的调用边界为 `forward(self, x, t)`。`src/onescience/models/pinnsformer/pinnsformer.py:97`
- `models.pinnsformer.pinnsformer.PINNsformer2D` 的调用边界为 `forward(self, x, y, t)`。`src/onescience/models/pinnsformer/pinnsformer.py:125`
- `models.pinnsformer.pinn.PINNs1D` 的调用边界为 `forward(self, x, t)`。`src/onescience/models/pinnsformer/pinn.py:9`

# main_functions

输入坐标拼接后经过序列投影、注意力和读出；基线 PINNs、FLS、QRes 用各自前向实现。

# execution_resources

需要 PyTorch。高阶 PDE 残差要保留所需计算图，配点数、时间片数和导数阶数影响内存。

# operation_limits

自动微分需针对真实传入模型的坐标。先查坐标归一化的量纲及序列时间轴，再解释边界与域内残差。

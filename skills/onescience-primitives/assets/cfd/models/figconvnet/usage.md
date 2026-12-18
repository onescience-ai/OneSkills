# launch

`onescience.models.cfd_benchmark.FIGConvUNet.Model` 内部构造 `onescience.models.figconvnet.FIGConvUNet`。通过基准包装器训练时要求 `space_dim=3`。

FIGConvUNet 从 vertices 构造点表示，也接受对齐的 features。包围盒和网格分解随构造配置固定，forward 应解包点特征与 drag_pred。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.figconvnet.figconvunet import FIGConvUNet

print("onescience.models.figconvnet.figconvunet.FIGConvUNet", inspect.signature(FIGConvUNet))
print("onescience.models.figconvnet.figconvunet.FIGConvUNet.forward", inspect.signature(FIGConvUNet.forward))
PY
```

# input_schema

vertices 定义物理坐标，features 可省略或与顶点逐项对齐。构造指定 aabb、各因式分解网格布局及采样方法。

# runtime_interfaces

forward(vertices, features=None) 实际返回 (point_features, drag_pred)。第二项是图级读出，是否有效由配置确定。

- `models.figconvnet.figconvunet.FIGConvUNet` 的调用边界为 `forward(self, vertices: Tensor, features: Optional[Tensor]=None)`。`src/onescience/models/figconvnet/figconvunet.py:107`

# main_functions

点特征投影到多个网格，分辨率组内卷积及组间通信后再映射回输入点。

# execution_resources

需要 PyTorch 与对应投影、邻域和 Torch 扩展。三条因式网格的分辨率及 hidden_channels 决定显存。

# operation_limits

签名上的 Tensor 注解与实际二元组不同。出现点数或顺序异常时回查包围盒、点到网格索引和输出投影。

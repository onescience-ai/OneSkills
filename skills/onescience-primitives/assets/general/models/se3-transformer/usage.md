# launch

启动 SE(3) 图网络前需配好图、相对边几何与各阶特征通道。节点与图级池化入口分别对应不同输出契约。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.se3_transformer.transformer import SE3Transformer
from onescience.models.se3_transformer.transformer import SE3TransformerPooled
from onescience.models.se3_transformer.fiber import Fiber

print("onescience.models.se3_transformer.transformer.SE3Transformer", inspect.signature(SE3Transformer))
print("onescience.models.se3_transformer.transformer.SE3Transformer.forward", inspect.signature(SE3Transformer.forward))
print("onescience.models.se3_transformer.transformer.SE3TransformerPooled", inspect.signature(SE3TransformerPooled))
print("onescience.models.se3_transformer.transformer.SE3TransformerPooled.forward", inspect.signature(SE3TransformerPooled.forward))
print("onescience.models.se3_transformer.fiber.Fiber", inspect.signature(Fiber))
PY
```

# input_schema

输入图、各阶 fiber 特征和相对边几何必须对应同一节点及边序。可选 basis 需使用同一表示和图。

# runtime_interfaces

SE3Transformer 返回按阶组织的节点表征，SE3TransformerPooled 增加按图聚合。Fiber 定义各阶通道。

- `models.se3_transformer.transformer.SE3Transformer` 的调用边界为 `forward(self, graph: DGLGraph, node_feats: Dict[str, Tensor], edge_feats: Optional[Dict[str, Tensor]]=None, basis: Optional[Dict[str, Tensor]]=None)`。`src/onescience/models/se3_transformer/transformer.py:62`
- `models.se3_transformer.transformer.SE3TransformerPooled` 的调用边界为 `forward(self, graph, node_feats, edge_feats, basis=None)`。`src/onescience/models/se3_transformer/transformer.py:182`
- `models.se3_transformer.fiber.Fiber` 的调用边界为 `__init__(self, structure)`。`src/onescience/models/se3_transformer/fiber.py:37`

# main_functions

几何基参与等变消息计算，注意力沿图连接更新分阶特征。池化只作用在与图归属一致的表征。

# execution_resources

依赖 PyTorch、DGL 及等变运算环境。图边数、表示阶数和各阶通道决定内存。

# operation_limits

不得用相同向量长度推断表示等价。用旋转后的同一图检查向量层和标量层输出，保留节点重排关系。

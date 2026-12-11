# launch

这些结构表征层由上游模型提供坐标、表示维度和掩码。核对刚体变换、成对偏置和有效位置各自的输入输出粒度。

当前源码的几何与掩码组件依赖注册表中的 Geometry、Mask 等入口。当前 onescience.registry 缺少这些导出。下面从仓库根目录查看定义。

```sh
python - <<'PY'
import ast
from pathlib import Path

targets = [
    ('src/onescience/modules/layer/layers/reconstruction/Geometry/BackboneBuilder.py', 'BackboneBuilder', ['forward']),
    ('src/onescience/modules/layer/layers/reconstruction/Geometry/RigidTransform.py', 'RigidTransform', []),
    ('src/onescience/modules/layer/layers/reconstruction/Pair_Representation/PairBias.py', 'PairBias', ['forward']),
    ('src/onescience/modules/layer/layers/reconstruction/Mask/AttentionMask.py', 'AttentionMask', []),
]

for filename, symbol, methods in targets:
    tree = ast.parse(Path(filename).read_text())
    item = next(node for node in tree.body if getattr(node, "name", None) == symbol)
    if isinstance(item, ast.ClassDef):
        functions = {node.name: node for node in item.body if isinstance(node, ast.FunctionDef)}
        for name in ("__init__", *methods):
            if name in functions:
                print(f"{symbol}.{name}({ast.unparse(functions[name].args)})")
    else:
        print(f"{symbol}({ast.unparse(item.args)})")
PY
```

# input_schema

内部结构层按所属模型接收坐标、表示及掩码。刚体、序列和成对表征须先对齐索引与参考坐标系。

# runtime_interfaces

RigidTransform 与 BackboneBuilder 提供几何层，PairBias 和 AttentionMask 定义成对偏置和有效位按何种轴传播。

- `modules.layer.layers.reconstruction.Geometry.BackboneBuilder.BackboneBuilder` 的调用边界为 `forward(self, rigid_transforms, atom_mask=None)`。`src/onescience/modules/layer/layers/reconstruction/Geometry/BackboneBuilder.py:8`
- `modules.layer.layers.reconstruction.Geometry.RigidTransform.RigidTransform` 的调用边界为 `__init__(self, rotation: torch.Tensor, translation: torch.Tensor)`。`src/onescience/modules/layer/layers/reconstruction/Geometry/RigidTransform.py:7`
- `modules.layer.layers.reconstruction.Pair_Representation.PairBias.PairBias` 的调用边界为 `forward(self, pair_repr)`。`src/onescience/modules/layer/layers/reconstruction/Pair_Representation/PairBias.py:8`
- `modules.layer.layers.reconstruction.Mask.AttentionMask.AttentionMask` 的对象定义。`src/onescience/modules/layer/layers/reconstruction/Mask/AttentionMask.py:7`

# main_functions

对现有结构表征可检查坐标变换、成对特征与掩码如何传递；不同层的注册类别从调用路径辨识。

# execution_resources

使用对应 PyTorch 环境及上层模型的注册机制。当前提交缺少 Geometry、Mask 等注册表导出，接口可静态阅读。

# operation_limits

按模组配置判断输入和结果轴。刚体变换结果在等价坐标下检查，应在有效位上比较。

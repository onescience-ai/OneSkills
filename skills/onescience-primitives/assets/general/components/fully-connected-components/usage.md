# launch

FCLayer 接收特征末维，卷积全连接层接收空间张量。由上层配置确定激活和通道，构造前检查所用 style 的输入轴。

当前提交的 FCLayer 实现依赖缺失的 onescience.modules.fc.activations。下面从仓库根目录查看构造和 forward 参数。

```sh
python - <<'PY'
import ast
from pathlib import Path

targets = [
    ('src/onescience/modules/fc/fclayer.py', 'FCLayer', ['forward']),
    ('src/onescience/modules/fc/fclayer.py', 'Conv2dFCLayer', ['forward']),
    ('src/onescience/modules/fc/onefc.py', 'OneFC', ['forward']),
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

FCLayer 输入特征在末维；Conv2dFCLayer 接收 (B,C,H,W)。根据构造器提供宽度、激活及可选归一化。

# runtime_interfaces

OneFC(style, **kwargs) 根据注册实现分发，FCLayer 和卷积全连接层沿各自特征轴完成映射。

- `modules.fc.fclayer.FCLayer` 的调用边界为 `forward(self, x: Tensor)`。`src/onescience/modules/fc/fclayer.py:11`
- `modules.fc.fclayer.Conv2dFCLayer` 的调用边界为 `forward(self, x: Tensor)`。`src/onescience/modules/fc/fclayer.py:161`
- `modules.fc.onefc.OneFC` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/fc/onefc.py:10`

# main_functions

线性层在末维投影。点卷积逐空间位置改变通道，激活及权重参数化按构造配置应用。

# execution_resources

需要 PyTorch 和 FCLayer 使用的激活组件。当前提交缺少内部 fc.activations，静态检查可用，运行需相容源码。

# operation_limits

改变特征宽度时同步调整后续层和 checkpoint。用上游约定区分特征末维与卷积 channel 轴。

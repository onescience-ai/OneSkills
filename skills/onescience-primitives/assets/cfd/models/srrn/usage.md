# launch

SRResNet 接收 (B,C,D,H,W) 的低分辨率场。体素重排倍数与输出网格配套，先检查通道和各轴尺寸。

当前源码的 SRResNet 导入了未随该提交提供的 onescience.models.layers。下面从仓库根目录读取源码签名，运行前需要兼容的模型实现。

```sh
python - <<'PY'
import ast
from pathlib import Path

targets = [
    ('src/onescience/models/srrn/super_res_net.py', 'SRResNet', ['forward']),
    ('src/onescience/models/srrn/super_res_net.py', 'PixelShuffle3d', ['forward']),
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

输入 in_vars 是 (B,C,D,H,W) 体场。低分辨率与目标维持同一物理域，放大倍数按三维空间轴解释。

# runtime_interfaces

SRResNet.forward 返回高分辨率体场，PixelShuffle3d 在子像素卷积后把通道重排到三个空间轴。

- `models.srrn.super_res_net.SRResNet` 的调用边界为 `forward(self, in_vars: Tensor)`。`src/onescience/models/srrn/super_res_net.py:32`
- `models.srrn.super_res_net.PixelShuffle3d` 的调用边界为 `forward(self, input: Tensor)`。`src/onescience/models/srrn/super_res_net.py:211`

# main_functions

卷积与残差层生成可重排特征，再根据 scale 提升体素分辨率。

# execution_resources

需要兼容模型源码和 PyTorch。当前提交依赖缺失的 onescience.models.layers，可先运行 launch 中的静态检查。

# operation_limits

重排输入通道必须和 scale 的立方匹配。输出尺寸正确时仍要按 D、H、W 各轴验证物理位置对齐。

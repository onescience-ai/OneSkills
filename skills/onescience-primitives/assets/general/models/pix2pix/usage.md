# launch

以条件网格作为生成器输入。先从构造器核对维数、输入输出通道与下采样尺度，再应用匹配权重和归一化配置。

当前源码的 Pix2Pix 导入了未随该提交提供的 onescience.models.layers。下面从仓库根目录读取源码签名，运行前需要兼容的模型实现。

```sh
python - <<'PY'
import ast
from pathlib import Path

targets = [
    ('src/onescience/models/pix2pix/pix2pix.py', 'Pix2Pix', ['forward']),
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

生成器接收配置对应的条件网格，按构造的空间维数、输入通道和下采样级别准备。

# runtime_interfaces

Pix2Pix.forward(input) 输出目标网格。ResnetBlock 是生成器内部同尺度处理层。

- `models.pix2pix.pix2pix.Pix2Pix` 的调用边界为 `forward(self, input: Tensor)`。`src/onescience/models/pix2pix/pix2pix.py:31`

# main_functions

下采样卷积将条件编码到残差主干，后段反卷积或对应恢复层还原空间。

# execution_resources

使用兼容源实现和 PyTorch。当前提交导入缺失的 onescience.models.layers，launch 提供源码签名检查。完整运行还需配套权重及数据。

# operation_limits

先修复或选用满足该内部依赖的源码版本。含奇数空间尺寸时检查下采样与恢复能否和目标网格对齐。

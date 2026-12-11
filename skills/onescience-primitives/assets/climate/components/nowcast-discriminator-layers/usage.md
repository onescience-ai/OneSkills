# launch

临近预报训练器把生成场和观测场送入判别器。训练配置应固定网格和变量布局，谱归一化只包装对应参数层。

SpaDiscriminator 使用顶层 DBlock 导入。当前包路径下该导入无法解析。下面从仓库根目录查看各层签名。

```sh
python - <<'PY'
import ast
from pathlib import Path

targets = [
    ('src/onescience/modules/layer/discrimination/DBlock2.py', 'LBlockDown', ['forward']),
    ('src/onescience/modules/layer/discrimination/SpaDiscriminator.py', 'SpaDiscriminator', ['forward']),
    ('src/onescience/modules/layer/discrimination/spectralNormalization.py', 'SpectralNorm', ['forward']),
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

空间判别分支使用同布局的真实与生成场，时空输入保持训练器定义的序列和变量维。

# runtime_interfaces

SpaDiscriminator 负责组织层级判别，DBlock 类是中间块，SpectralNorm 包装参数层。

- `modules.layer.discrimination.DBlock2.LBlockDown` 的调用边界为 `forward(self, x)`。`src/onescience/modules/layer/discrimination/DBlock2.py:5`
- `modules.layer.discrimination.SpaDiscriminator.SpaDiscriminator` 的调用边界为 `forward(self, x)`。`src/onescience/modules/layer/discrimination/SpaDiscriminator.py:9`
- `modules.layer.discrimination.spectralNormalization.SpectralNorm` 的调用边界为 `forward(self, *args)`。`src/onescience/modules/layer/discrimination/spectralNormalization.py:9`

# main_functions

组内卷积/下采样生成判别特征，谱归一化改变指定层的参数使用方式。

# execution_resources

需要 PyTorch 及相应源码环境。当前提交的 SpaDiscriminator 顶层 DBlock 导入不可解析，launch 提供静态核查。

# operation_limits

验证时将判别器输入归一化和批次结构与生成器对应。不要使用不匹配的单时刻或单变量替代训练布局。

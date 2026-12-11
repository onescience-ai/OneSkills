# launch

由完整预测模型提供状态、时间步与演化函数。检查数值积分入口与模型内状态的布局，按同样的时效比较结果。

OneEvolution 的演化分支包含对缺失的 onescience.modules.evolution.module 的导入。下面从仓库根目录查看入口的定义。

```sh
python - <<'PY'
import ast
from pathlib import Path

targets = [
    ('src/onescience/modules/evolution/neural_ode.py', 'NeuralODEIntegrator', ['forward']),
    ('src/onescience/modules/evolution/oneevolution.py', 'OneEvolution', []),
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

NeuralODEIntegrator 所需当前状态、时间步和演化函数由上游给出。临近预报分支使用其模型变量和空间布局。

- NeuralODEIntegrator 接收任意形状的非空浮点 y0，以及严格单调递增或递减的有限一维 times。func(t,y) 返回与 y 同形、同 dtype、同设备的导数。

# runtime_interfaces

OneEvolution 负责样式分发。前向返回下一状态或模型演化场，具体由积分器或生成网络分支定义。

- integrator(y0,times) 返回 (len(times),*y0.shape)，首项就是 y0。method 可用 euler 或 rk4，每个相邻时间段均分为 steps_per_interval 个子步。

- `modules.evolution.neural_ode.NeuralODEIntegrator` 的调用边界为 `forward(self, y0, times)`。`src/onescience/modules/evolution/neural_ode.py:14`
- `modules.evolution.oneevolution.OneEvolution` 的调用边界为 `__init__(self, style='nowcastnet')`。`src/onescience/modules/evolution/oneevolution.py:53`

# main_functions

数值积分依选定演化函数更新状态，临近预报路线按天气模型内部状态约定递推。

# execution_resources

需要 PyTorch 及对应分支依赖。当前源码中部分演化分支的内部模块不可解析，launch 可核查定义，完整运行需兼容源码版本。

# operation_limits

保证时间步、变量单位和初始状态一致。回放时先检查单步与边界条件，再比较多步累计误差。

- 积分器采用固定步数并保留反向图。刚性问题和误差控制需从外部选择合适的时间离散，不可把更多子步当成误差已达标的证据。

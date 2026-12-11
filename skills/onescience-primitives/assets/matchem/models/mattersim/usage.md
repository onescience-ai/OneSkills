# launch

原子结构的单点应用可经计算器封装启动，模型研究可直接核对 M3Gnet。两条路径都需使用同一权重版本及训练所用周期构图。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.mattersim.adapter import load_calculator
from onescience.models.mattersim.mattersim import M3Gnet

print("onescience.models.mattersim.adapter.load_calculator", inspect.signature(load_calculator))
print("onescience.models.mattersim.mattersim.M3Gnet", inspect.signature(M3Gnet))
print("onescience.models.mattersim.mattersim.M3Gnet.forward", inspect.signature(M3Gnet.forward))
PY
```

单点示例可选择模型权重和设备。输入与权重匹配关系见同目录 inference/README.md。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/matchem/mattersim
python inference/single_point.py --help
```

# input_schema

输入用匹配权重的周期邻域、原子序、晶胞和元素映射。ASE 单点接口以结构对象或文件提供数据。

# runtime_interfaces

M3Gnet.forward 为图模型入口。load_calculator 供单点任务包装，按封装请求能量、力或应力。

- `models.mattersim.adapter.load_calculator` 的调用边界为 `load_calculator(checkpoint: str | os.PathLike | None=None, device: str | None=None, **kwargs)`。`src/onescience/models/mattersim/adapter.py:51`
- `models.mattersim.mattersim.M3Gnet` 的调用边界为 `forward(self, input: Dict[str, torch.Tensor], dataset_idx: int=-1)`。`src/onescience/models/mattersim/mattersim.py:20`

# main_functions

原子和边嵌入进入图交互层，按结构聚合能量。配置决定单位与派生性质的读出。

# execution_resources

需要 PyTorch、相应图构建及 ASE 环境、模型 checkpoint。批量结构内存取决于原子和边数以及是否计算导数。

# operation_limits

结构支持的物种和图截断必须与权重一致。确认应力单位及返回选项后再与基准比较，保留原子序解释力。

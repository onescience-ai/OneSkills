# launch

ModuleWrapper 管理导出的 TorchScript 组件，组件接口随导出版本和裁剪尺度配套。分析已保存结果时从 StructureCandidates 对齐 CIF、排序记录、PAE、PDE 和 pLDDT 的候选维。sorted 同步重排候选及其字段。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.chai1.chai1 import ModuleWrapper
from onescience.models.chai1.chai1 import StructureCandidates

print("onescience.models.chai1.chai1.ModuleWrapper", inspect.signature(ModuleWrapper))
print("onescience.models.chai1.chai1.StructureCandidates", inspect.signature(StructureCandidates))
print("onescience.models.chai1.chai1.StructureCandidates.sorted", inspect.signature(StructureCandidates.sorted))
PY
```

# input_schema

读取已有候选时对齐 cif_paths、ranking_data、PAE/PDE 的候选轴和两条 token 轴，以及 pLDDT 的候选轴和单 token 轴。

# runtime_interfaces

StructureCandidates.sorted() 新建按 aggregate_score 降序排列的对象，同步重排路径、排序记录及质量张量。ModuleWrapper 是导出组件的包装。

- StructureCandidates 构造时检查 CIF 文件、ranking_data 和 PAE 的候选数量。sorted() 同步重排 pde、pae、plddt 和对应文件。

- `models.chai1.chai1.ModuleWrapper` 的调用边界为 `__init__(self, jit_module)`。`src/onescience/models/chai1/chai1.py:118`
- `models.chai1.chai1.StructureCandidates` 的调用边界为 `sorted(self)`。`src/onescience/models/chai1/chai1.py:288`

# main_functions

ModuleWrapper 按导出组件的裁剪分支分派并管理输入输出设备。StructureCandidates 同时保存结构文件和按候选索引的内部评价量。

# execution_resources

模型包装依赖 PyTorch、结构数据工具和所用导出版本。分析保存结果时需模型版本、文件路径及候选到样本的索引。

# operation_limits

只重排 CIF 路径会破坏与质量字段的配对。PAE/PDE 的两条 token 轴不能直接当成原子坐标索引。候选排序分数属于模型评价量。

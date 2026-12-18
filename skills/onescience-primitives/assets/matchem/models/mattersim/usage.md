# launch

**微调入口**：从 `onescience.utils.mattersim.trainer` 导入 `FineTuneConfig` 和 `finetune`，以 `finetune(config)` 启动微调，或调用 `MatterSimTrainer.fit()`。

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

# input_schema

**FineTuneConfig 默认值**：必填 `train_data_path`，验证集 `valid_data_path=None`。默认 `epochs=1000`、`batch_size=16`、`lr=2e-4`、`seed=42`、`cutoff=5.0`、`threebody_cutoff=4.0`。默认包含力、不含应力；只有能量标签时显式设置 `include_forces=False`。

以下为本地权重的单轮试跑，路径由调用方传入，默认保存目录为 `./results`：

```python
from onescience.utils.mattersim.trainer import FineTuneConfig, finetune

def trial(train_path, valid_path, checkpoint):
    cfg = FineTuneConfig(train_data_path=train_path, valid_data_path=valid_path,
                         checkpoint=checkpoint, epochs=1, batch_size=1,
                         ckpt_interval=1)
    return finetune(cfg)
```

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

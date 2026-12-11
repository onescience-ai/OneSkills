# launch

这些函数为等变模型准备 tensor product 的表示和布局。调用方应提供与下游运算一致的 irreps、通道和生成的指令列表。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.func_utils.mace_irreps_tools import tp_out_irreps_with_instructions
from onescience.modules.func_utils.mace_irreps_tools import linear_out_irreps
from onescience.modules.func_utils.mace_irreps_tools import reshape_irreps

print("onescience.modules.func_utils.mace_irreps_tools.tp_out_irreps_with_instructions", inspect.signature(tp_out_irreps_with_instructions))
print("onescience.modules.func_utils.mace_irreps_tools.linear_out_irreps", inspect.signature(linear_out_irreps))
print("onescience.modules.func_utils.mace_irreps_tools.reshape_irreps", inspect.signature(reshape_irreps))
print("onescience.modules.func_utils.mace_irreps_tools.reshape_irreps.forward", inspect.signature(reshape_irreps.forward))
PY
```

# input_schema

irreps 相关函数消费上下游的分阶表示、通道配置和 tensor product 所需参数，几何辅助函数按图索引或坐标布局消费资源。

# runtime_interfaces

tp_out_irreps_with_instructions 为 tensor product 输出目标表示与指令；linear_out_irreps 推导线性层输出表示。

- `modules.func_utils.mace_irreps_tools.tp_out_irreps_with_instructions` 的调用边界为 `tp_out_irreps_with_instructions(irreps1: o3.Irreps, irreps2: o3.Irreps, target_irreps: o3.Irreps)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:15`
- `modules.func_utils.mace_irreps_tools.linear_out_irreps` 的调用边界为 `linear_out_irreps(irreps: o3.Irreps, target_irreps: o3.Irreps)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:47`
- `modules.func_utils.mace_irreps_tools.reshape_irreps` 的调用边界为 `forward(self, tensor: torch.Tensor)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:66`

# main_functions

根据表示块、输入输出通道和排列生成组合关系，reshape_irreps 辅助整理消费端的张量布局。

# execution_resources

需要对应等变库和 PyTorch。运行前确认所选函数属于同一模型的表示实现，测试可使用少量标量及高阶块。

# operation_limits

相同总通道数可对应不同分阶结构。改变基、宇称或阶次后同步重算指令和布局。

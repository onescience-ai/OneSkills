# launch

FuXi 在进入窗口或 patch 计算前需要与目标块大小相容的张量尺寸。调用 padding 函数后应按相同轴顺序移除补齐区域。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.func_utils.fuxi_utils import get_pad3d
from onescience.modules.func_utils.fuxi_utils import get_pad2d

print("onescience.modules.func_utils.fuxi_utils.get_pad3d", inspect.signature(get_pad3d))
print("onescience.modules.func_utils.fuxi_utils.get_pad2d", inspect.signature(get_pad2d))
PY
```

# input_schema

get_pad3d/get_pad2d 使用待分块尺寸和窗口或目标尺寸。轴顺序按 FuXi 的 token 网格组织。

# runtime_interfaces

辅助函数返回相应 padding；父模型应用后执行窗口计算，再恢复到原始有效区域。

- `modules.func_utils.fuxi_utils.get_pad3d` 的调用边界为 `get_pad3d(input_resolution, window_size)`。`src/onescience/modules/func_utils/fuxi_utils.py:4`
- `modules.func_utils.fuxi_utils.get_pad2d` 的调用边界为 `get_pad2d(input_resolution, window_size)`。`src/onescience/modules/func_utils/fuxi_utils.py:37`

# main_functions

计算能使各轴与窗口适配的补齐量，供对应二维、三维路径交接。

# execution_resources

依赖库随实际辅助函数与 FuXi 模型而定。静态布局检查可用非整除的 H、W 或压力层样例。

# operation_limits

去 padding 时保持和输入同一轴顺序。窗口、patch 以及是否包含气压层轴需配套核对。

# launch


按坐标查询、规则网格或图拓扑选择算子。训练或评估走对应 PDE 样例，先固定数据划分、网格和物理残差约定。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.pdenneval.deeponet import DeepONet
from onescience.models.pdenneval.fno import FNO2d
from onescience.models.pdenneval.mpnn import MPNN

print("onescience.models.pdenneval.deeponet.DeepONet", inspect.signature(DeepONet))
print("onescience.models.pdenneval.deeponet.DeepONet.forward", inspect.signature(DeepONet.forward))
print("onescience.models.pdenneval.fno.FNO2d", inspect.signature(FNO2d))
print("onescience.models.pdenneval.fno.FNO2d.forward", inspect.signature(FNO2d.forward))
print("onescience.models.pdenneval.mpnn.MPNN", inspect.signature(MPNN))
print("onescience.models.pdenneval.mpnn.MPNN.forward", inspect.signature(MPNN.forward))
PY
```

# input_schema

DeepONet 走函数采样和坐标查询，FNO/PINO 或 UNet/UNO 使用对应维度的规则网格，MPNN 使用点与图特征。

# runtime_interfaces

PDENNEval 提供多个模型实现。按 PDE 和数据形态选择分支，物理残差由相应训练或评估流程构造。

- `models.pdenneval.deeponet.DeepONet` 的调用边界为 `forward(self, inputs)`。`src/onescience/models/pdenneval/deeponet.py:62`
- `models.pdenneval.fno.FNO2d` 的调用边界为 `forward(self, x, grid)`。`src/onescience/models/pdenneval/fno.py:147`
- `models.pdenneval.mpnn.MPNN` 的调用边界为 `forward(self, data: Data, v: int=0)`。`src/onescience/models/pdenneval/mpnn.py:84`

# main_functions

算子模型完成场映射；PINO 分支的 Fourier 骨干与外部 PDE 残差共同构成验证路径。

# execution_resources

依赖 PyTorch、相关数据读入以及图分支依赖。比较模型时配套下载或准备同一版本的数据，记录张量分辨率。

# operation_limits

不同模型默认布局、维数和网格坐标不一定一致。用同样划分、归一化和物理量标准比较，分开统计数据误差和残差。

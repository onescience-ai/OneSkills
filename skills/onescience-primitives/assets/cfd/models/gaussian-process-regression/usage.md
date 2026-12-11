# launch

GPR 以训练设计矩阵和标量观测构造精确高斯过程。GPPLUS 还需要确认类别列。先看两种构造器及 predict 的噪声选项，拟合和预测使用同一列顺序。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.GPs.gpregression import GPR
from onescience.models.GPs.gpplus_model import GPPLUS

print("onescience.models.GPs.gpregression.GPR", inspect.signature(GPR))
print("onescience.models.GPs.gpregression.GPR.forward", inspect.signature(GPR.forward))
print("onescience.models.GPs.gpplus_model.GPPLUS", inspect.signature(GPPLUS))
print("onescience.models.GPs.gpplus_model.GPPLUS.forward", inspect.signature(GPPLUS.forward))
PY
```

# input_schema

GPR 用训练特征 train_x 的样本轴对齐 train_y 标量观测。GPPLUS 的类别列使用构造器指定的索引，测试矩阵沿用训练列顺序和类别编码。

# runtime_interfaces

GPR.forward 返回 gpytorch 的 MultivariateNormal。predict 面向读出均值和标准差，include_noise 控制是否经观测似然；GPPLUS 另有 predict_with_grad。

- `models.GPs.gpregression.GPR` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/GPs/gpregression.py:18`
- `models.GPs.gpplus_model.GPPLUS` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/models/GPs/gpplus_model.py:56`

# main_functions

forward 组合 mean_module 和 covar_module。GPPLUS 在协方差计算前将类别列映射到潜在表示，连续列继续使用对应数值尺度。

# execution_resources

需要 PyTorch 和 GPyTorch。精确核矩阵随训练样本数按平方增长，初次复核可用少量训练点和单批测试点比较噪声选项。

# operation_limits

均值和标准差对应预测空间。若上游标准化目标，应分别对均值和尺度做逆变换。新增类别或改变列索引需要重新核对嵌入定义。

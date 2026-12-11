# launch

使用 GenCastModel 的目标模板和驱动字段组织预报。单步和逐步接口的返回值由各自契约决定，输入坐标和时效与检查点配置配套。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.gencast.gencast import GenCastModel

print("onescience.models.gencast.gencast.GenCastModel", inspect.signature(GenCastModel))
print("onescience.models.gencast.gencast.GenCastModel.predict", inspect.signature(GenCastModel.predict))
print("onescience.models.gencast.gencast.GenCastModel.predict_stepwise", inspect.signature(GenCastModel.predict_stepwise))
PY
```

配置文件中的 profile 决定模型和数据组合，命令行可核对成员数和预报步数。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/earth/GenCast
python inference.py --help
```

# input_schema

使用带气象坐标的 inputs、targets_template 和 forcings，预测入口还需要参数树、状态及随机键。模板时效和驱动变量须一致。

# runtime_interfaces

predict 调用条件去噪预报。predict_stepwise 推进多个时刻并返回预测与状态。选定脚本 profile 后以其模型、数据和统计量组合为准。

- `models.gencast.gencast.GenCastModel` 的调用边界为 `predict(self, params, state, rng, inputs, targets_template, forcings)`，`predict_stepwise(self, params, state, rng, inputs: xarray.Dataset, targets_template: xarray.Dataset, forcings: xarray.Dataset, *, denoiser_fn, spherical_noise_fn)`。`src/onescience/models/gencast/gencast.py:165`

# main_functions

从检查点恢复图模型和归一化配置；逐步调用由模板确定变量和空间标签，采样成员复用这套标签。

# execution_resources

需要 JAX、Haiku、Jraph 和 xarray 等配套环境，以及相应权重和统计变量。设备内存取决于图、预报跨度与集合规模。

# operation_limits

不同 profile 的数据网格、时效和模型参数树应成套使用。核对随机键时记录成员索引，避免集合成员与时间轴混淆。

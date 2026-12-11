# launch

UMA 骨干选择旋转表示、径向基和等变层。专家路由和图缓存取决于上游配置，先用小图对齐索引、dtype 和表示维。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.uma_so3_layers import SO3_Linear
from onescience.modules.layer.uma_so2_layers import SO2_Convolution
from onescience.modules.layer.uma_radial import GaussianSmearing

print("onescience.modules.layer.uma_so3_layers.SO3_Linear", inspect.signature(SO3_Linear))
print("onescience.modules.layer.uma_so3_layers.SO3_Linear.forward", inspect.signature(SO3_Linear.forward))
print("onescience.modules.layer.uma_so2_layers.SO2_Convolution", inspect.signature(SO2_Convolution))
print("onescience.modules.layer.uma_so2_layers.SO2_Convolution.forward", inspect.signature(SO2_Convolution.forward))
print("onescience.modules.layer.uma_radial.GaussianSmearing", inspect.signature(GaussianSmearing))
print("onescience.modules.layer.uma_radial.GaussianSmearing.forward", inspect.signature(GaussianSmearing.forward))
PY
```

# input_schema

输入随 UMA 分支提供原子、边、球谐阶次及局部旋转基。MOLE 分支还要与父模型的专家配置对齐。

# runtime_interfaces

SO3_Linear、SO2_Convolution 和 GaussianSmearing 各处理分阶、旋转或径向表征。使用模型专有接口保留对应布局。

- `modules.layer.uma_so3_layers.SO3_Linear` 的调用边界为 `forward(self, input_embedding)`。`src/onescience/modules/layer/uma_so3_layers.py:10`
- `modules.layer.uma_so2_layers.SO2_Convolution` 的调用边界为 `forward(self, x: torch.Tensor, x_edge: torch.Tensor)`。`src/onescience/modules/layer/uma_so2_layers.py:69`
- `modules.layer.uma_radial.GaussianSmearing` 的调用边界为 `forward(self, dist)`。`src/onescience/modules/layer/uma_radial.py:36`

# main_functions

径向展开编码距离，SO(2) 和 SO(3) 层更新各阶特征，图和旋转辅助函数维护边到节点及坐标变换。

# execution_resources

需要 PyTorch 和相容的等变层。缓存与 CUDA 图路径依输入拓扑及设备，资源随阶次、通道和邻居数增长。

# operation_limits

先核对不使用缓存时的数值，再验证缓存与上游图的有效性。相同张量宽度不能代替表示和专家索引的配对。

# launch

图采样需提供节点映射和粗细级别。经纬度重网格需要明确经纬坐标与目标分辨率，验收时核查面积积分。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.sample.SpatialGraphDownsample import SpatialGraphDownsample
from onescience.modules.sample.SpatialGraphUpsample import SpatialGraphUpsample
from onescience.modules.sample.conservative_regrid import ConservativeLatLonRegrid

print("onescience.modules.sample.SpatialGraphDownsample.SpatialGraphDownsample", inspect.signature(SpatialGraphDownsample))
print("onescience.modules.sample.SpatialGraphDownsample.SpatialGraphDownsample.forward", inspect.signature(SpatialGraphDownsample.forward))
print("onescience.modules.sample.SpatialGraphUpsample.SpatialGraphUpsample", inspect.signature(SpatialGraphUpsample))
print("onescience.modules.sample.SpatialGraphUpsample.SpatialGraphUpsample.forward", inspect.signature(SpatialGraphUpsample.forward))
print("onescience.modules.sample.conservative_regrid.ConservativeLatLonRegrid", inspect.signature(ConservativeLatLonRegrid))
print("onescience.modules.sample.conservative_regrid.ConservativeLatLonRegrid.forward", inspect.signature(ConservativeLatLonRegrid.forward))
PY
```

# input_schema

图采样使用坐标、粗细图和节点映射；ConservativeLatLonRegrid 使用源和目标经纬度。晶体流匹配采用自己的周期几何状态。

# runtime_interfaces

SpatialGraphDownsample/SpatialGraphUpsample 执行图上的降采样和恢复，ConservativeLatLonRegrid 输出目标格点场。

- `modules.sample.SpatialGraphDownsample.SpatialGraphDownsample` 的调用边界为 `forward(self, x, pos, edge_index=None)`。`src/onescience/modules/sample/SpatialGraphDownsample.py:6`
- `modules.sample.SpatialGraphUpsample.SpatialGraphUpsample` 的调用边界为 `forward(self, x_down, pos_down, pos_up)`。`src/onescience/modules/sample/SpatialGraphUpsample.py:6`
- `modules.sample.conservative_regrid.ConservativeLatLonRegrid` 的调用边界为 `forward(self, field: Tensor, mask: Tensor | None=None)`。`src/onescience/modules/sample/conservative_regrid.py:36`

# main_functions

点映射决定特征来自哪些邻域。守恒重网格使用配套面积或重叠度量处理分辨率变化。

# execution_resources

需要 PyTorch 和所选图/重网格后端。大网格权重矩阵或邻域索引可能需要缓存，验证时先用可解析小几何。

# operation_limits

改变坐标顺序或经纬周期定义需重新生成映射。验收重网格时对照面积积分、常量场和无效点处理。

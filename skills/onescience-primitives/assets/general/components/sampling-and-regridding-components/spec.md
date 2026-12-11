# component_info

图的下采样和上采样、守恒重网格与晶体流匹配。

实现入口包括 `SpatialGraphDownsample`, `SpatialGraphUpsample`, `ConservativeLatLonRegrid`, `CrystalFlowMatching`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

重网格验证面积或网格度量，图采样核对索引，流匹配按自身几何条件解释。

- `SpatialGraphDownsample.forward` 调用的对象成员包括 `scorer`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`

# input_schema

源图或栅格、目标分辨率、坐标映射及采样所需条件。

- `SpatialGraphDownsample.forward` 的形参包括 `x`、`pos`、`edge_index`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`
- `SpatialGraphUpsample.forward` 的形参包括 `x_down`、`pos_down`、`pos_up`。`src/onescience/modules/sample/SpatialGraphUpsample.py:36`
- `ConservativeLatLonRegrid.forward` 的形参包括 `field`、`mask`。`src/onescience/modules/sample/conservative_regrid.py:72`
- `CrystalFlowMatching.forward` 的形参包括 `initial`、`target`、`time`、`batch`。`src/onescience/modules/sample/crystal_flow_matching.py:64`
- `CrystalFlowMatching.sample` 的形参包括 `velocity_field`、`initial`、`steps`。`src/onescience/modules/sample/crystal_flow_matching.py:100`

# output_schema

上下采样结果、目标格点场或晶体流变量。

- `SpatialGraphDownsample.forward` 的源码返回分支包括 元组 `(x_pooled, pos_pooled, edge_index_pooled, perm)`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`
- `SpatialGraphUpsample.forward` 的源码返回分支包括 `x_up`。`src/onescience/modules/sample/SpatialGraphUpsample.py:36`
- `ConservativeLatLonRegrid.forward` 的源码返回分支包括 元组 `(mapped, coverage.clamp(0, 1))`。`src/onescience/modules/sample/conservative_regrid.py:72`
- `CrystalFlowMatching.forward` 的源码返回分支包括 元组 `(interpolated, CrystalFlowState(displacement, lattice_velocity))`。`src/onescience/modules/sample/crystal_flow_matching.py:64`
- `CrystalFlowMatching.sample` 的源码返回分支包括 `state`。`src/onescience/modules/sample/crystal_flow_matching.py:100`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `SpatialGraphDownsample` 的构造或函数参数包括 `in_channels`、`pool_method='random'`、`ratio=0.5`、`r=0.1`、`max_num_neighbors=64`。`src/onescience/modules/sample/SpatialGraphDownsample.py:6`
- `ConservativeLatLonRegrid` 的构造或函数参数包括 `source_lat_edges`、`source_lon_edges`、`target_lat_edges`、`target_lon_edges`。`src/onescience/modules/sample/conservative_regrid.py:36`

# key_dependencies

相关源码可见外部导入 `torch`、`torch_geometric`。

# usage_and_risks

保留点映射和网格度量，守恒检验按具体插值和面积权重定义执行。

- `SpatialGraphDownsample.forward` 条件 `edge_index is None` 成立时抛出 `ValueError`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`
- `ConservativeLatLonRegrid.forward` 条件 `mask.dtype != torch.bool or mask.device != field.device` 成立时抛出 `ValueError`。`src/onescience/modules/sample/conservative_regrid.py:72`
- `ConservativeLatLonRegrid.forward` 条件 `not torch.isfinite(field[valid]).all()` 成立时抛出 `ValueError`。`src/onescience/modules/sample/conservative_regrid.py:72`
- `CrystalFlowMatching.forward` 条件 `target.fractional_positions.shape != pos.shape or target.lattice_parameters.shape != parameters.shape` 成立时抛出 `ValueError`。`src/onescience/modules/sample/crystal_flow_matching.py:64`
- `CrystalFlowMatching.forward` 条件 `pos.shape[:-2] != parameters.shape[:-1]` 成立时抛出 `ValueError`。`src/onescience/modules/sample/crystal_flow_matching.py:64`
- `CrystalFlowMatching.forward` 条件 `pos.ndim != 2 or parameters.ndim != 2 or batch.shape != (pos.shape[0],)` 成立时抛出 `ValueError`。`src/onescience/modules/sample/crystal_flow_matching.py:64`
- `CrystalFlowMatching.sample` 条件 `steps < 1` 成立时抛出 `ValueError`。`src/onescience/modules/sample/crystal_flow_matching.py:100`

几何映射不能仅依靠 H、W 或节点总数推断。权重、mask 和原坐标对应表应一起交接。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.sampling-and-regridding-components`。

- `src/onescience/modules/sample/SpatialGraphDownsample.py`
- `src/onescience/modules/sample/SpatialGraphUpsample.py`
- `src/onescience/modules/sample/conservative_regrid.py`
- `src/onescience/modules/sample/crystal_flow_matching.py`

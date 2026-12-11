# description

图的下采样和上采样、守恒重网格与晶体流匹配。

# when_to_use

需要守恒的格点转换使用面积或实际网格度量。图的上采样与下采样保留索引，晶体流分支保留周期几何。

# inputs

源图或栅格、目标分辨率、坐标映射及采样所需条件。

`SpatialGraphDownsample.forward` 的形参包括 `x`、`pos`、`edge_index`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`

# outputs

上下采样结果、目标格点场或晶体流变量。

`SpatialGraphDownsample.forward` 的源码返回分支包括 元组 `(x_pooled, pos_pooled, edge_index_pooled, perm)`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`

# procedure

1. 记录分支选择、张量布局、设备与数据类型。
2. 重网格验证面积或网格度量，图采样核对索引，流匹配按自身几何条件解释。
3. 用常量场和具有已知面积积分的场对照重网格，再检查目标端点及无效区域。图路线核对降采样再恢复的节点顺序。

# constraints

保留点映射和网格度量，守恒检验按具体插值和面积权重定义执行。

- `SpatialGraphDownsample.forward` 条件 `edge_index is None` 成立时抛出 `ValueError`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`
- `ConservativeLatLonRegrid.forward` 条件 `mask.dtype != torch.bool or mask.device != field.device` 成立时抛出 `ValueError`。`src/onescience/modules/sample/conservative_regrid.py:72`
- `ConservativeLatLonRegrid.forward` 条件 `not torch.isfinite(field[valid]).all()` 成立时抛出 `ValueError`。`src/onescience/modules/sample/conservative_regrid.py:72`

# next_phase_recommendation

几何映射不能仅依靠 H、W 或节点总数推断。权重、mask 和原坐标对应表应一起交接。

# fallback

若输入组织或返回对象不符，检查所选实现的构造与前向签名，用最小样例对照维度。

入口不匹配时，从首个失败形参或字段追到实际实现。`SpatialGraphDownsample.forward` 的形参包括 `x`、`pos`、`edge_index`。`src/onescience/modules/sample/SpatialGraphDownsample.py:53`

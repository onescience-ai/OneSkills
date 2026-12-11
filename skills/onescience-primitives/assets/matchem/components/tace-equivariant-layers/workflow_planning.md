# description

TACE 的径向基、长程层、表示布局和多种等变张量后端。

# when_to_use

首先识别模型消费 Cartesian、e3nn 或 Equinox 的表示。基变换、表示布局及等变操作跟随后端选择。

# inputs

图拓扑、相对几何、分阶基及后端所需布局。

`factorial` 的形参包括 `n`。`src/onescience/modules/layer/tace/angular.py:21`

# outputs

等变层表征、径向特征或读出项。

`factorial` 的源码返回分支包括 `result`。`src/onescience/modules/layer/tace/angular.py:21`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 按 cart、e3nn 或 Equinox 表示匹配组件，用旋转或平移等价输入校验张量约定。
3. 以同一原子图的旋转样本对照分阶特征或读出，分开验证径向、局部边和长程项的输入输出。

# constraints

cart、e3nn 与 Equinox 实现使用各自的表示及权重布局。

- `e3nnCueTensorProduct.forward` 条件 `ws is None` 成立时抛出 `ValueError`。`src/onescience/modules/layer/tace/backends/cue/_tp_uuu.py:77`
- `generate_cueq_uuu_paths` 条件 `mul1 != mul2` 成立时抛出 `ValueError`。`src/onescience/modules/layer/tace/backends/cue/paths.py:103`
- `indexed_mul_scale_gather_cpu` 条件 `segment_index is None` 成立时抛出 `RuntimeError`。`src/onescience/modules/layer/tace/backends/eqt/equitorch/nn/sparse_product.py:10`

# next_phase_recommendation

不同后端的表示和权重布局分别管理。加入低阶/高阶块需复核表示连接、配置键与训练权重。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`factorial` 的形参包括 `n`。`src/onescience/modules/layer/tace/angular.py:21`

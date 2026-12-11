# description

eSEN 的 SO(3) 表示、径向/角向特征和局部等变算子。

# when_to_use

选择 `resolve_esen_jd_path`, `init_edge_rot_mat`, `wigner_D`, `rotation_to_wigner`, `Edgewise` 所属实现时，需要按任务数据和预期输出核对下列条件。

重点核对表示阶数、旋转约定和图边索引，同一模型配置下验证局部算子。

# inputs

等变原子特征，以及按具体层提供的图拓扑、相对位移或径向基。

`resolve_esen_jd_path` 的形参包括 `jd_path`。`src/onescience/modules/func_utils/esen_path_utils.py:11`

# outputs

更新后的等变表征或分阶张量。

`resolve_esen_jd_path` 的源码返回分支包括 `str(path)`、`resolve_jd_path()`。`src/onescience/modules/func_utils/esen_path_utils.py:11`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 重点核对表示阶数、旋转约定和图边索引，同一模型配置下验证局部算子。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

保持所需阶数、旋转约定和权重配置。

- `init_edge_rot_mat` 断言 `torch.max(vec_dot) < 0.99`。`src/onescience/modules/layer/esen/common/rotation.py:19`
- `EquivariantLayerNormArray` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/esen/nn/layer_norm.py:46`
- `EquivariantLayerNormArraySphericalHarmonics` 构造阶段断言 `normalization in ['norm', 'component']`。`src/onescience/modules/layer/esen/nn/layer_norm.py:121`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`resolve_esen_jd_path` 的形参包括 `jd_path`。`src/onescience/modules/func_utils/esen_path_utils.py:11`

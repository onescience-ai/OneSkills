# description

Equiformer V3 的原子边旋转、径向投影及等变注意力。

# when_to_use

选择 `resolve_equiformer_v3_jd_path`, `check_activation_name`, `get_activation`, `has_scalars`, `GraphDropPath` 所属实现时，需要按任务数据和预期输出核对下列条件。

先固定边序及球谐约定，再用同一结构的旋转样本检验对应输出。

# inputs

原子图特征、边方向、球谐阶数与径向参数。

`resolve_equiformer_v3_jd_path` 的形参包括 `jd_path`。`src/onescience/modules/func_utils/equiformer_v3_path_utils.py:11`

# outputs

旋转、投影或等变消息变换后的特征。

`resolve_equiformer_v3_jd_path` 的源码返回分支包括 `str(path)`、`resolve_jd_path()`。`src/onescience/modules/func_utils/equiformer_v3_path_utils.py:11`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先固定边序及球谐约定，再用同一结构的旋转样本检验对应输出。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

输入、输出和 Wigner 变换采用配套的球谐阶数及边序。

- `EquivariantDropout.forward` 断言 `len(x.shape) == 3`。`src/onescience/modules/layer/equiformer_v3/drop.py:73`
- `init_edge_rot_mat` 断言 `torch.max(vec_dot) < 0.99`。`src/onescience/modules/layer/equiformer_v3/edge_rot_mat.py:11`
- `PolynomialEnvelope` 构造阶段断言 `exponent > 0`。`src/onescience/modules/layer/equiformer_v3/envelope.py:4`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`resolve_equiformer_v3_jd_path` 的形参包括 `jd_path`。`src/onescience/modules/func_utils/equiformer_v3_path_utils.py:11`

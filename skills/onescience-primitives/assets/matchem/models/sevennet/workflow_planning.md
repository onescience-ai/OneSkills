# description

SevenNet 用 E(3) 等变原子图网络预测势能，并提供模型构建和 checkpoint 配置入口。

# when_to_use

有兼容的元素类型和邻域图时用于势函数输出。区分源码模型、训练 checkpoint 和部署接口。

# inputs

配置或 checkpoint，以及匹配化学物种映射和 cutoff 的图数据。

`build_E3_equivariant_model` 的形参包括 `config`、`parallel`。`src/onescience/models/sevennet/model_build.py:445`

# outputs

依据配置返回能量、力及可选应力量。

`build_E3_equivariant_model` 的源码返回分支包括 `[AtomGraphSequential(patch_modules(layers, config), **common_args) for layers in layers_list]`、`AtomGraphSequential(patch_modules(layers, config), **common_args)`。`src/onescience/models/sevennet/model_build.py:458`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 在同一构型上验证 checkpoint 和生成的图约定，再检查部署入口的精度与输出。
3. 用同一周期构型核对三类入口的单位和字典键，检查原子与结构归属。

# constraints

图键、化学物种映射和 cutoff 与权重保持一致。分别核对预训练文件和部署格式。

- `build_E3_equivariant_model` 断言 `len(irreps_manual) == num_convolution_layer + 1`。`src/onescience/models/sevennet/model_build.py:458`
- `assert_atoms` 断言 `len(atoms1) == len(atoms2)`。`src/onescience/models/sevennet/checkpoint.py:59`
- `assert_atoms` 断言 `acl(atoms1.get_cell(), atoms2.get_cell())`。`src/onescience/models/sevennet/checkpoint.py:59`

# next_phase_recommendation

调整 cutoff、类型映射或部署后端前，检查权重兼容与图生成配置。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`build_E3_equivariant_model` 的形参包括 `config`、`parallel`。`src/onescience/models/sevennet/model_build.py:445`

# architecture_overview

SevenNet 用 E(3) 等变原子图网络预测势能，并提供模型构建和 checkpoint 配置入口。

有兼容的元素类型和邻域图时用于势函数输出。区分源码模型、训练 checkpoint 和部署接口。

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `build_E3_equivariant_model` 的构造或函数参数包括 `config`、`parallel=False`。`src/onescience/models/sevennet/model_build.py:445`
- `build_E3_equivariant_model` 的构造或函数参数包括 `config`、`parallel`。`src/onescience/models/sevennet/model_build.py:452`
- `build_E3_equivariant_model` 的构造或函数参数包括 `config`、`parallel=False`。`src/onescience/models/sevennet/model_build.py:458`
- `SevenNetCheckpoint` 的构造或函数参数包括 `checkpoint_path`。`src/onescience/models/sevennet/checkpoint.py:220`
- `assert_atoms` 的构造或函数参数包括 `atoms1`、`atoms2`、`rtol=1e-05`、`atol=1e-06`。`src/onescience/models/sevennet/checkpoint.py:59`

# architecture_structure

E(3) 等变消息传递对原子邻域建模，通过图级读出及导数计算得到势函数输出。

# input_schema

配置或 checkpoint，以及匹配化学物种映射和 cutoff 的图数据。

- `build_E3_equivariant_model` 的形参包括 `config`、`parallel`。`src/onescience/models/sevennet/model_build.py:445`
- `build_E3_equivariant_model` 的形参包括 `config`、`parallel`。`src/onescience/models/sevennet/model_build.py:452`
- `build_E3_equivariant_model` 的形参包括 `config`、`parallel`。`src/onescience/models/sevennet/model_build.py:458`
- `assert_atoms` 的形参包括 `atoms1`、`atoms2`、`rtol`、`atol`。`src/onescience/models/sevennet/checkpoint.py:59`
- `copy_state_dict` 的形参包括 `state_dict`。`src/onescience/models/sevennet/checkpoint.py:80`

# output_schema

依据配置返回能量、力及可选应力量。

- `build_E3_equivariant_model` 的源码返回分支包括 `[AtomGraphSequential(patch_modules(layers, config), **common_args) for layers in layers_list]`、`AtomGraphSequential(patch_modules(layers, config), **common_args)`。`src/onescience/models/sevennet/model_build.py:458`
- `copy_state_dict` 的源码返回分支包括 `{key: copy_state_dict(value) for key, value in state_dict.items()}`、`[copy_state_dict(item) for item in state_dict]`、`state_dict.clone()`、`state_dict`。`src/onescience/models/sevennet/checkpoint.py:80`

# shape_transformations

沿节点和边计算隐变量，再将原子贡献按结构分组。

# key_dependencies

相关源码可见外部导入 `ase`、`e3nn`、`packaging`、`pandas`、`torch`、`torch_geometric`。

OneScience 内部导入包括 `onescience.models.sevennet`。

# common_modification_points

调整 cutoff、类型映射或部署后端前，检查权重兼容与图生成配置。

在同一构型上验证 checkpoint 和生成的图约定，再检查部署入口的精度与输出。

# implementation_risks

图键、化学物种映射和 cutoff 与权重保持一致。分别核对预训练文件和部署格式。

- `build_E3_equivariant_model` 断言 `len(irreps_manual) == num_convolution_layer + 1`。`src/onescience/models/sevennet/model_build.py:458`
- `assert_atoms` 断言 `len(atoms1) == len(atoms2)`。`src/onescience/models/sevennet/checkpoint.py:59`
- `assert_atoms` 断言 `acl(atoms1.get_cell(), atoms2.get_cell())`。`src/onescience/models/sevennet/checkpoint.py:59`
- `assert_atoms` 断言 `acl(atoms1.get_potential_energy(), atoms2.get_potential_energy())`。`src/onescience/models/sevennet/checkpoint.py:59`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `matchem.models.sevennet`。

- `src/onescience/models/sevennet/model_build.py`
- `src/onescience/models/sevennet/checkpoint.py`
- `src/onescience/models/sevennet/atom_graph_data.py`

# component_info

模型共用的几何和张量变换辅助接口。

实现入口包括 `reshape_irreps`, `tp_out_irreps_with_instructions`, `linear_out_irreps`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

根据消费者确定单位和坐标顺序，选取可对照的简单几何核对索引与缓存。

# input_schema

网格几何、节点位置、索引或张量形状，按辅助函数给定。

- `reshape_irreps.forward` 的形参包括 `tensor`。`src/onescience/modules/func_utils/mace_irreps_tools.py:80`
- `tp_out_irreps_with_instructions` 的形参包括 `irreps1`、`irreps2`、`target_irreps`。`src/onescience/modules/func_utils/mace_irreps_tools.py:15`
- `linear_out_irreps` 的形参包括 `irreps`、`target_irreps`。`src/onescience/modules/func_utils/mace_irreps_tools.py:47`

# output_schema

相应的几何索引、变换或模型辅助数据。

- `reshape_irreps.forward` 的源码返回分支包括 `torch.cat(out, dim=-1)`、`torch.cat(out, dim=-2)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:80`
- `tp_out_irreps_with_instructions` 的源码返回分支包括 元组 `(irreps_out, instructions)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:15`
- `linear_out_irreps` 的源码返回分支包括 `o3.Irreps(irreps_mid)`。`src/onescience/modules/func_utils/mace_irreps_tools.py:47`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `reshape_irreps` 的构造或函数参数包括 `irreps`、`cueq_config=None`。`src/onescience/modules/func_utils/mace_irreps_tools.py:66`
- `tp_out_irreps_with_instructions` 的构造或函数参数包括 `irreps1`、`irreps2`、`target_irreps`。`src/onescience/modules/func_utils/mace_irreps_tools.py:15`
- `linear_out_irreps` 的构造或函数参数包括 `irreps`、`target_irreps`。`src/onescience/modules/func_utils/mace_irreps_tools.py:47`

# key_dependencies

相关源码可见外部导入 `e3nn`、`torch`。

OneScience 内部导入包括 `onescience.modules.equivariant`。

# usage_and_risks

调用方规定单位、坐标轴、数据类型和缓存范围。

- `linear_out_irreps` 条件 `not found` 成立时抛出 `RuntimeError`。`src/onescience/modules/func_utils/mace_irreps_tools.py:47`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.model-geometry-utilities`。

- `src/onescience/modules/func_utils/mace_irreps_tools.py`

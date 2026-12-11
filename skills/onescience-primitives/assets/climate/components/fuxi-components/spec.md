# component_info

FuXi 模型的网格和窗口辅助函数。

实现入口包括 `get_pad3d`, `get_pad2d`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

用同一 patch 与窗口配置做划分到恢复的往返检查。

# input_schema

天气网格及窗口配置，视辅助函数输入。

- `get_pad3d` 的形参包括 `input_resolution`、`window_size`。`src/onescience/modules/func_utils/fuxi_utils.py:4`
- `get_pad2d` 的形参包括 `input_resolution`、`window_size`。`src/onescience/modules/func_utils/fuxi_utils.py:37`

# output_schema

窗口划分、恢复或相关的索引结果。

- `get_pad3d` 的源码返回分支包括 元组 `(padding_left, padding_right, padding_top, padding_bottom, padding_front, padding_back)`。`src/onescience/modules/func_utils/fuxi_utils.py:4`
- `get_pad2d` 的源码返回分支包括 `padding[:4]`。`src/onescience/modules/func_utils/fuxi_utils.py:37`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `get_pad3d` 的构造或函数参数包括 `window_size`、`input_resolution`。`src/onescience/modules/func_utils/fuxi_utils.py:4`
- `get_pad2d` 的构造或函数参数包括 `window_size`、`input_resolution`。`src/onescience/modules/func_utils/fuxi_utils.py:37`

# key_dependencies

相关源码可见外部导入 `torch`。

# usage_and_risks

使用配套 patch、窗口和张量轴。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.fuxi-components`。

- `src/onescience/modules/func_utils/fuxi_utils.py`

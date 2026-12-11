# component_info

AFNO 频域混合算子与 style 分发。

实现入口包括 `OneAFNO`。保留原始入口所属模块，以其定义解析本卡列出的分支。

OneAFNO 将构造配置交给已注册的 AFNO 实现，将 forward(x) 的输入和返回值原样传递。底层实现负责频域变换与空间布局。使用时保留主干规定的 patch 形状和通道分组。见 src/onescience/modules/afno/oneafno.py:12。

# purpose

核对位置和通道布局，再检查保留模态、分块可整除性及网格恢复。

- `OneAFNO.forward` 调用的对象成员包括 `afno`。`src/onescience/modules/afno/oneafno.py:27`

# input_schema

规则网格或 patch token，按 AFNO 风格传入频域分块参数。

- `OneAFNO.forward` 的形参包括 `x`。`src/onescience/modules/afno/oneafno.py:27`

# output_schema

频域混合后的特征，叠加到原模型的空间表示。

- `OneAFNO.forward` 的源码返回分支包括 `self.afno(x)`。`src/onescience/modules/afno/oneafno.py:27`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `OneAFNO` 的构造或函数参数包括 `style`。`src/onescience/modules/afno/oneafno.py:12`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

窗口、通道块和频带设置必须与 patch 特征布局吻合。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.afno-components`。

- `src/onescience/modules/afno/oneafno.py`

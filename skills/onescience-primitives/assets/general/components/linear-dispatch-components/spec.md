# component_info

线性组件的 style 分发和特定线性算子。

实现入口包括 `OneLinear`。保留原始入口所属模块，以其定义解析本卡列出的分支。

OneLinear 根据 style 构建 ProtenixLinear、ProtenixLinearNoBias 或 ProtenixBiasInitLinear。调用方保留输入宽度和 bias 配置，以选定的线性实现为准。见 src/onescience/modules/linear/onelinear.py:5。

# purpose

查所选线性实现的参数共享和初始化逻辑，再检查输入及输出宽度。

- `OneLinear.forward` 调用的对象成员包括 `Linear`。`src/onescience/modules/linear/onelinear.py:26`

# input_schema

末维特征与线性 style 对应的构造参数。

# output_schema

线性变换后的特征。

- `OneLinear.forward` 的源码返回分支包括 `self.Linear(*args, **kwargs)`。`src/onescience/modules/linear/onelinear.py:26`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `OneLinear` 的构造或函数参数包括 `style`。`src/onescience/modules/linear/onelinear.py:18`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

检查输入输出宽度、参数初始化以及子类接口。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.linear-dispatch-components`。

- `src/onescience/modules/linear/onelinear.py`

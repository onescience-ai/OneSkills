# component_info

全连接层及其统一分发入口。

实现入口包括 `FCLayer`, `Conv1dFCLayer`, `Conv2dFCLayer`, `OneFC`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

核对激活、宽度与初始化，先做最小输入的 shape 对齐。

- `FCLayer.forward` 调用的对象成员包括 `linear`、`activation_fn`。`src/onescience/modules/fc/fclayer.py:69`
- `Conv1dFCLayer.forward` 调用的对象成员包括 `conv`、`apply_activation`。`src/onescience/modules/fc/fclayer.py:155`
- `Conv2dFCLayer.forward` 调用的对象成员包括 `conv`、`apply_activation`。`src/onescience/modules/fc/fclayer.py:195`
- `OneFC.forward` 调用的对象成员包括 `fc`。`src/onescience/modules/fc/onefc.py:26`

# input_schema

末维匹配输入宽度的特征张量。

- `FCLayer.forward` 的形参包括 `x`。`src/onescience/modules/fc/fclayer.py:69`
- `Conv1dFCLayer.forward` 的形参包括 `x`。`src/onescience/modules/fc/fclayer.py:155`
- `Conv2dFCLayer.forward` 的形参包括 `x`。`src/onescience/modules/fc/fclayer.py:195`

# output_schema

按构造配置投影到目标宽度的特征。

- `FCLayer.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fc/fclayer.py:69`
- `Conv1dFCLayer.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fc/fclayer.py:155`
- `Conv2dFCLayer.forward` 的源码返回分支包括 `x`。`src/onescience/modules/fc/fclayer.py:195`
- `OneFC.forward` 的源码返回分支包括 `self.fc(*args, **kwargs)`。`src/onescience/modules/fc/onefc.py:26`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `FCLayer` 的构造或函数参数包括 `in_features`、`out_features`、`activation_fn=None`、`weight_norm=False`、`activation_par=None`、`weight_fact=False`。`src/onescience/modules/fc/fclayer.py:11`
- `Conv1dFCLayer` 的构造或函数参数包括 `in_features`、`out_features`、`activation_fn=None`、`activation_par=None`、`weight_norm=False`。`src/onescience/modules/fc/fclayer.py:118`
- `Conv2dFCLayer` 的构造或函数参数包括 `in_channels`、`out_channels`、`activation_fn=None`、`activation_par=None`。`src/onescience/modules/fc/fclayer.py:161`
- `OneFC` 的构造或函数参数包括 `style`。`src/onescience/modules/fc/onefc.py:10`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

核对特征轴、激活和模型宽度。

- `FCLayer` 构造阶段条件 `weight_norm and weight_fact` 成立时抛出 `ValueError`。`src/onescience/modules/fc/fclayer.py:11`
- `Conv1dFCLayer` 构造阶段条件 `weight_norm` 成立时抛出 `NotImplementedError`。`src/onescience/modules/fc/fclayer.py:118`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `general.components.fully-connected-components`。

- `src/onescience/modules/fc/fclayer.py`
- `src/onescience/modules/fc/onefc.py`

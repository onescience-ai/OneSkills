# component_info

单体和成对表征的更新层及统一分发。

实现入口包括 `OnePairformer`。保留原始入口所属模块，以其定义解析本卡列出的分支。

OnePairformer 将调用转发给注册的具体实现。单体表征按 token 编排，成对表征具有两个 token 轴。选取某版时应从上游识别 token 与成对掩码的来源。见 src/onescience/modules/pairformer/onepairformer.py:17。

# purpose

核对所属模型版本及掩码的行列轴，用接口定义解释更新结果。

# input_schema

单体与成对表征和对应掩码。

# output_schema

更新后的单体或成对表征。

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

按版本绑定掩码、行列轴和通道布局。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.components.pairformer-components`。

- `src/onescience/modules/pairformer/onepairformer.py`

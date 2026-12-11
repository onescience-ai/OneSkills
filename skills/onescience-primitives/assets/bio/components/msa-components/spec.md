# component_info

多序列比对的表征、聚合与样式分发。

实现入口包括 `OneMSA`。保留原始入口所属模块，以其定义解析本卡列出的分支。

OneMSA 保留上层接口并将调用交给已选实现。分析中间表示时区分按比对行和列组织的张量、成对表征以及各自的有效位置掩码。见 src/onescience/modules/msa/onemsa.py:9。

# purpose

按上游版本复核行、列和掩码定义，再对照同一输入解释输出。

# input_schema

多序列比对表征、有效行列掩码及配套成对特征。

# output_schema

经过更新的比对或成对表征。

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

行轴、列轴和有效位置掩码由所属模型定义。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.components.msa-components`。

- `src/onescience/modules/msa/onemsa.py`

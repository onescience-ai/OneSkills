# component_info

融合多变量或多层气象场，包含分布式气象融合实现。

实现入口包括 `OneFuser`。保留原始入口所属模块，以其定义解析本卡列出的分支。

OneFuser 从注册表构建实际融合器。并行融合器的切分与通信由具体实现负责。替换时应检查完整变量轴、窗口组织和阶段间张量交接。见 src/onescience/modules/fuser/onefuser.py:18。

# purpose

先统一变量和气压层顺序，再检查窗口与分区上的输出张量。

- `OneFuser.forward` 调用的对象成员包括 `fuser`。`src/onescience/modules/fuser/onefuser.py:36`

# input_schema

气象 token、分辨率与多变量布局，分布式分支另需并行配置。

# output_schema

融合后的气象表示。

- `OneFuser.forward` 的源码返回分支包括 `self.fuser(*args, **kwargs)`。`src/onescience/modules/fuser/onefuser.py:36`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `OneFuser` 的构造或函数参数包括 `style`。`src/onescience/modules/fuser/onefuser.py:18`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules._lazy`。

# usage_and_risks

在进入融合层前保持变量轴、窗口形状和分区通信契约。

气压层展平顺序与窗口尺寸由消费模型定义。分区间的特征不能只按 tensor shape 猜测其语义。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.weather-fuser-components`。

- `src/onescience/modules/fuser/onefuser.py`

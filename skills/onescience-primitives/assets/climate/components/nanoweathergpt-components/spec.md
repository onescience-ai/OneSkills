# component_info

NanoWeatherGPT 的注意力、MLP、Transformer 块和气象辅助接口。

实现入口包括 `NanoWeatherGPTAttention`, `init_weights`, `NanoWeatherGPTMlp`, `NanoWeatherGPTBlock`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

使用相同模型宽度和序列长度检查自回归掩码，再校验预测步。

- `NanoWeatherGPTAttention.forward` 调用的对象成员包括 `c_attn(x).split`、`c_attn`、`attn_drop`、`resid_drop`、`c_proj`。`src/onescience/modules/attention/nanoweathergptattention.py:41`
- `NanoWeatherGPTMlp.forward` 调用的对象成员包括 `drop`、`c_proj`、`gelu`、`c_fc`。`src/onescience/modules/mlp/nanoweathergptmlp.py:30`
- `NanoWeatherGPTBlock.forward` 调用的对象成员包括 `attn`、`ln_1`、`mlp`、`ln_2`。`src/onescience/modules/transformer/nanoweathergptblock.py:32`

# input_schema

气象离散 token 表征及 Transformer 配置。

- `NanoWeatherGPTAttention.forward` 的形参包括 `x`。`src/onescience/modules/attention/nanoweathergptattention.py:41`
- `init_weights` 的形参包括 `module`。`src/onescience/modules/func_utils/nanoweathergpt_utils.py:35`
- `NanoWeatherGPTMlp.forward` 的形参包括 `x`。`src/onescience/modules/mlp/nanoweathergptmlp.py:30`
- `NanoWeatherGPTBlock.forward` 的形参包括 `x`。`src/onescience/modules/transformer/nanoweathergptblock.py:32`

# output_schema

注意力、MLP、块输出或气象辅助数据。

- `NanoWeatherGPTAttention.forward` 的源码返回分支包括 `self.resid_drop(self.c_proj(y))`。`src/onescience/modules/attention/nanoweathergptattention.py:41`
- `NanoWeatherGPTMlp.forward` 的源码返回分支包括 `self.drop(self.c_proj(self.gelu(self.c_fc(x))))`。`src/onescience/modules/mlp/nanoweathergptmlp.py:30`
- `NanoWeatherGPTBlock.forward` 的源码返回分支包括 `x`。`src/onescience/modules/transformer/nanoweathergptblock.py:32`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `NanoWeatherGPTAttention` 的构造或函数参数包括 `config`。`src/onescience/modules/attention/nanoweathergptattention.py:19`
- `init_weights` 的构造或函数参数包括 `module`。`src/onescience/modules/func_utils/nanoweathergpt_utils.py:35`
- `NanoWeatherGPTMlp` 的构造或函数参数包括 `config`。`src/onescience/modules/mlp/nanoweathergptmlp.py:16`
- `NanoWeatherGPTBlock` 的构造或函数参数包括 `config`。`src/onescience/modules/transformer/nanoweathergptblock.py:18`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.attention`、`onescience.modules.func_utils`、`onescience.modules.mlp`。

# usage_and_risks

用模型元数据对齐时间、patch 和通道布局。

- `NanoWeatherGPTAttention` 构造阶段断言 `config.n_embd % config.n_head == 0`。`src/onescience/modules/attention/nanoweathergptattention.py:19`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.nanoweathergpt-components`。

- `src/onescience/modules/attention/nanoweathergptattention.py`
- `src/onescience/modules/func_utils/nanoweathergpt_utils.py`
- `src/onescience/modules/mlp/nanoweathergptmlp.py`
- `src/onescience/modules/transformer/nanoweathergptblock.py`

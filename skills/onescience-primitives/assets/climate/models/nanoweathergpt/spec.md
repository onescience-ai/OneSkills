# architecture_overview

NanoWeatherGPT 以 (B,T) 整数 token 为输入。forward 返回 (logits, loss)，targets 缺省时 loss 为 None。

`NanoWeatherGPT` 的成员中，`transformer` 对应 `nn.ModuleDict`、`lm_head` 对应 `nn.Linear`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:39`

# parameter_scale

词表大小、嵌入宽度、层数和最大上下文均由配置控制。

- `NanoWeatherGPT` 的构造或函数参数包括 `config`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:39`

# architecture_structure

token 和位置嵌入相加后经 Transformer 块处理，词表投影与 token 嵌入共享权重。

- `NanoWeatherGPT` 的构造成员包括 `transformer`（`nn.ModuleDict`）、`lm_head`（`nn.Linear`）。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:39`

# input_schema

形状 (B,T) 的整数 token，可选同形目标 token。

- `NanoWeatherGPT.forward` 的形参包括 `idx`、`targets`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`
- `NanoWeatherGPT.generate` 的形参包括 `idx`、`max_new_tokens`、`temperature`、`top_k`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:85`

# output_schema

返回 logits 与 loss，缺少 targets 时 loss 为 None。

- `NanoWeatherGPT.forward` 的源码返回分支包括 元组 `(logits, loss)`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`
- `NanoWeatherGPT.generate` 的源码返回分支包括 `idx`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:85`

# shape_transformations

输入 (B,T) 整数索引变为 (B,T,d_model) 再投影到词表；损失计算对 batch 和位置展平。

- `NanoWeatherGPT.generate` 中 `idx` 取 `torch.cat((idx, next_tok), dim=1)`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:85`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.models.meta`、`onescience.modules.func_utils`、`onescience.modules.transformer`。

相关组件原语为 `climate.components.nanoweathergpt-components`。

# common_modification_points

改最大上下文会影响位置嵌入与裁剪。添加变量或更换量化时须重新匹配词表和数据编解码。

- `NanoWeatherGPT.forward` 调用的对象成员包括 `transformer.drop`、`transformer.wte`、`transformer.wpe`、`transformer.ln_f`、`lm_head`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`

# implementation_risks

词表、位置长度和天气数据的离散化须配套。T 上限由 config.block_size 决定。单步指标和闭环 rollout 分开评估。

- `NanoWeatherGPT.forward` 断言 `T <= self.config.block_size`。`src/onescience/models/nanoweathergpt/nanoweathergpt.py:61`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.nanoweathergpt`。

- `src/onescience/models/nanoweathergpt/nanoweathergpt.py`

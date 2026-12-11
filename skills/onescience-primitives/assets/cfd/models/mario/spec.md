# architecture_overview

MARIO 的模型包保留几何编码器、条件神经场、解码器和损失的兼容导出，各组件实现在 modules 中。

`GeometryEncoder` 的成员中，`field` 对应 `ModulatedNeuralField`。`src/onescience/modules/encoder/mario_encoder.py:14`

# parameter_scale

公开构造参数和变体规模见使用说明中的原生签名。

- `GeometryEncoder` 的构造或函数参数包括 `latent_dim=8`、`hidden_dim=256`、`hidden_layers=5`、`fourier_features=64`、`fourier_sigma=1.0`。`src/onescience/modules/encoder/mario_encoder.py:14`
- `MarioDecoder` 的构造或函数参数包括 `local_dim=6`、`output_dim=4`、`condition_dim=10`、`hidden_dim=256`、`hidden_layers=5`、`fourier_features=64`、`hyper_depth=3`、`hyper_hidden_dim=256`、`fourier_sigma=1.0`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `ModulatedNeuralField` 的构造或函数参数包括 `input_dim`、`output_dim`、`condition_dim`、`hidden_dim=256`、`hidden_layers=5`、`fourier_features=64`、`hyper_depth=3`、`hyper_hidden_dim=256`、`fourier_sigma=1.0`。`src/onescience/modules/layer/mario_neural_field.py:12`
- `FourierFeatures` 的构造或函数参数包括 `input_dim`、`num_features=64`、`sigma=1.0`。`src/onescience/modules/embedding/mario_fourier_embedding.py:11`
- `HyperNetwork` 的构造或函数参数包括 `condition_dim`、`output_dim`、`depth=3`、`hidden_dim=256`。`src/onescience/modules/mlp/mario_hypernetwork.py:8`

# architecture_structure

模型包通过兼容导出连接 GeometryEncoder、HyperNetwork、ModulatedNeuralField 和 MarioDecoder。

- `GeometryEncoder` 的构造成员包括 `field`（`ModulatedNeuralField`）。`src/onescience/modules/encoder/mario_encoder.py:14`
- `MarioDecoder` 的构造成员包括 `field`（`ModulatedNeuralField`）。`src/onescience/modules/decoder/mario_decoder.py:10`
- `ModulatedNeuralField` 的构造成员包括 `fourier`（`FourierFeatures`）、`in_proj`（`nn.Linear`）、`layers`（`nn.ModuleList`）、`out_proj`（`nn.Linear`）、`hyper`（`HyperNetwork`）。`src/onescience/modules/layer/mario_neural_field.py:12`
- `HyperNetwork` 的构造成员包括 `net`（`nn.Linear`）、`net`（`nn.Sequential`）。`src/onescience/modules/mlp/mario_hypernetwork.py:8`

# input_schema

上游构造的几何、坐标、可选条件及掩码，按各组件接口传递。

- `GeometryEncoder.encode` 的形参包括 `coords`、`sdf`、`mask`、`steps`、`inner_lr`、`create_graph`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `MarioDecoder.forward` 的形参包括 `local_x`、`condition`。`src/onescience/modules/decoder/mario_decoder.py:48`
- `ModulatedNeuralField.forward` 的形参包括 `x`、`condition`。`src/onescience/modules/layer/mario_neural_field.py:59`
- `FourierFeatures.forward` 的形参包括 `x`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`
- `HyperNetwork.forward` 的形参包括 `condition`。`src/onescience/modules/mlp/mario_hypernetwork.py:47`

# output_schema

几何表征、查询坐标处的预测或掩码损失，取决于被调用组件。

- `GeometryEncoder.encode` 的源码返回分支包括 `latent`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `MarioDecoder.forward` 的源码返回分支包括 `self.field(local_x, condition)`。`src/onescience/modules/decoder/mario_decoder.py:48`
- `ModulatedNeuralField.forward` 的源码返回分支包括 `self.out_proj(h)`。`src/onescience/modules/layer/mario_neural_field.py:59`
- `FourierFeatures.forward` 的源码返回分支包括 `torch.cat([torch.cos(projected), torch.sin(projected)], dim=-1)`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`
- `HyperNetwork.forward` 的源码返回分支包括 `self.net(condition)`。`src/onescience/modules/mlp/mario_hypernetwork.py:47`

# shape_transformations

几何表征为条件神经场提供上下文，在指定查询坐标处返回场值。

- `GeometryEncoder.encode` 中 `sdf` 取 `sdf.unsqueeze(-1)`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `ModulatedNeuralField.forward` 中 `shifts` 取 `self.hyper(condition).view(condition.shape[0], self.hidden_layers, self.hidden_dim)`。`src/onescience/modules/layer/mario_neural_field.py:59`
- `FourierFeatures.forward` 中返回 `torch.cat([torch.cos(projected), torch.sin(projected)], dim=-1)`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`

# key_dependencies

OneScience 内部导入包括 `onescience.modules.decoder`、`onescience.modules.embedding`、`onescience.modules.encoder`、`onescience.modules.layer`、`onescience.modules.loss`、`onescience.modules.mlp`。

相关组件原语为 `cfd.components.mario-components`。

# common_modification_points

替换几何编码时同步检查 HyperNetwork 与神经场输入宽度。改变采样坐标时保留几何与查询轴的对应。

- `GeometryEncoder.encode` 调用的对象成员包括 `predict_sdf`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `MarioDecoder.forward` 调用的对象成员包括 `field`。`src/onescience/modules/decoder/mario_decoder.py:48`
- `ModulatedNeuralField.forward` 调用的对象成员包括 `hyper`、`in_proj`、`fourier`、`out_proj`。`src/onescience/modules/layer/mario_neural_field.py:59`

# implementation_risks

用同一坐标基准处理观测点、查询点及边界。区别网格表征与查询点输出。

- `GeometryEncoder` 构造阶段条件 `self.latent_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:14`
- `GeometryEncoder.encode` 条件 `coords.ndim != 3 or coords.shape[-1] != 2` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `GeometryEncoder.encode` 条件 `sdf.shape != (*coords.shape[:2], 1)` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `GeometryEncoder.encode` 条件 `mask.ndim not in (2, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `MarioDecoder` 构造阶段条件 `self.local_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `MarioDecoder` 构造阶段条件 `self.output_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `MarioDecoder` 构造阶段条件 `self.condition_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `ModulatedNeuralField` 构造阶段条件 `self.input_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/layer/mario_neural_field.py:12`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.models.mario`。

- `src/onescience/models/mario/mario.py`

- src/onescience/modules/encoder/mario_encoder.py
- src/onescience/modules/decoder/mario_decoder.py
- src/onescience/modules/layer/mario_neural_field.py

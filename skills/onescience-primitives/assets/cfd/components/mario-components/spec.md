# component_info

MARIO 的几何编码器、Fourier 位置特征、超网络、神经场和解码器。

实现入口包括 `MarioDecoder`, `FourierFeatures`, `GeometryEncoder`, `ModulatedNeuralField`, `masked_mse`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

追踪几何编码到神经场的坐标归一化，用同一查询点和有效掩码验证解码。

- `MarioDecoder.forward` 调用的对象成员包括 `field`。`src/onescience/modules/decoder/mario_decoder.py:48`
- `FourierFeatures.forward` 调用的对象成员包括 `basis.t`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`
- `GeometryEncoder.encode` 调用的对象成员包括 `predict_sdf`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `ModulatedNeuralField.forward` 调用的对象成员包括 `hyper`、`in_proj`、`fourier`、`out_proj`。`src/onescience/modules/layer/mario_neural_field.py:59`
- `HyperNetwork.forward` 调用的对象成员包括 `net`。`src/onescience/modules/mlp/mario_hypernetwork.py:47`

# input_schema

几何特征、空间坐标或条件向量，视编码器、超网络与解码器而定。

- `MarioDecoder.forward` 的形参包括 `local_x`、`condition`。`src/onescience/modules/decoder/mario_decoder.py:48`
- `FourierFeatures.forward` 的形参包括 `x`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`
- `GeometryEncoder.encode` 的形参包括 `coords`、`sdf`、`mask`、`steps`、`inner_lr`、`create_graph`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `ModulatedNeuralField.forward` 的形参包括 `x`、`condition`。`src/onescience/modules/layer/mario_neural_field.py:59`
- `masked_mse` 的形参包括 `pred`、`target`、`mask`。`src/onescience/modules/loss/mario_loss.py:49`
- `masked_channel_mse` 的形参包括 `pred`、`target`、`mask`。`src/onescience/modules/loss/mario_loss.py:68`
- `HyperNetwork.forward` 的形参包括 `condition`。`src/onescience/modules/mlp/mario_hypernetwork.py:47`

# output_schema

几何潜在特征、条件参数、查询场值或掩码损失。

- `MarioDecoder.forward` 的源码返回分支包括 `self.field(local_x, condition)`。`src/onescience/modules/decoder/mario_decoder.py:48`
- `FourierFeatures.forward` 的源码返回分支包括 `torch.cat([torch.cos(projected), torch.sin(projected)], dim=-1)`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`
- `GeometryEncoder.encode` 的源码返回分支包括 `latent`。`src/onescience/modules/encoder/mario_encoder.py:55`
- `ModulatedNeuralField.forward` 的源码返回分支包括 `self.out_proj(h)`。`src/onescience/modules/layer/mario_neural_field.py:59`
- `masked_mse` 的源码返回分支包括 `loss.mean()`、`(loss * aligned_mask).sum() / aligned_mask.sum().clamp_min(1.0) / loss.shape[-1]`。`src/onescience/modules/loss/mario_loss.py:49`
- `masked_channel_mse` 的源码返回分支包括 `(loss * aligned_mask).sum(dim=reduce_dims) / aligned_mask.sum().clamp_min(1.0)`。`src/onescience/modules/loss/mario_loss.py:68`
- `HyperNetwork.forward` 的源码返回分支包括 `self.net(condition)`。`src/onescience/modules/mlp/mario_hypernetwork.py:47`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `MarioDecoder` 的构造或函数参数包括 `local_dim=6`、`output_dim=4`、`condition_dim=10`、`hidden_dim=256`、`hidden_layers=5`、`fourier_features=64`、`hyper_depth=3`、`hyper_hidden_dim=256`、`fourier_sigma=1.0`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `FourierFeatures` 的构造或函数参数包括 `input_dim`、`num_features=64`、`sigma=1.0`。`src/onescience/modules/embedding/mario_fourier_embedding.py:11`
- `GeometryEncoder` 的构造或函数参数包括 `latent_dim=8`、`hidden_dim=256`、`hidden_layers=5`、`fourier_features=64`、`fourier_sigma=1.0`。`src/onescience/modules/encoder/mario_encoder.py:14`
- `ModulatedNeuralField` 的构造或函数参数包括 `input_dim`、`output_dim`、`condition_dim`、`hidden_dim=256`、`hidden_layers=5`、`fourier_features=64`、`hyper_depth=3`、`hyper_hidden_dim=256`、`fourier_sigma=1.0`。`src/onescience/modules/layer/mario_neural_field.py:12`
- `masked_mse` 的构造或函数参数包括 `mask=None`、`pred`、`target`。`src/onescience/modules/loss/mario_loss.py:49`
- `masked_channel_mse` 的构造或函数参数包括 `mask`、`pred`、`target`。`src/onescience/modules/loss/mario_loss.py:68`
- `HyperNetwork` 的构造或函数参数包括 `condition_dim`、`output_dim`、`depth=3`、`hidden_dim=256`。`src/onescience/modules/mlp/mario_hypernetwork.py:8`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules.embedding`、`onescience.modules.layer`、`onescience.modules.loss`、`onescience.modules.mlp`。

# usage_and_risks

用一致的坐标范围、几何条件和 mask 比较重建与查询结果。 模型包的原语 ID 为 `cfd.models.mario`。

- `MarioDecoder` 构造阶段条件 `self.local_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `MarioDecoder` 构造阶段条件 `self.output_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `MarioDecoder` 构造阶段条件 `self.condition_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/decoder/mario_decoder.py:10`
- `FourierFeatures` 构造阶段条件 `self.input_dim <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/mario_fourier_embedding.py:11`
- `FourierFeatures` 构造阶段条件 `self.num_features <= 0` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/mario_fourier_embedding.py:11`
- `FourierFeatures` 构造阶段条件 `not math.isfinite(self.sigma) or self.sigma < 0.0` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/mario_fourier_embedding.py:11`
- `FourierFeatures.forward` 条件 `x.ndim < 1` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`
- `FourierFeatures.forward` 条件 `x.shape[-1] != self.input_dim` 成立时抛出 `ValueError`。`src/onescience/modules/embedding/mario_fourier_embedding.py:51`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.mario-components`。

- `src/onescience/modules/decoder/mario_decoder.py`
- `src/onescience/modules/embedding/mario_fourier_embedding.py`
- `src/onescience/modules/encoder/mario_encoder.py`
- `src/onescience/modules/layer/mario_neural_field.py`
- `src/onescience/modules/loss/mario_loss.py`
- `src/onescience/modules/mlp/mario_hypernetwork.py`

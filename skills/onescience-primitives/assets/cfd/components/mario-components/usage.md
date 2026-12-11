# launch

完整 MARIO 推理由模型代码连接几何编码、条件参数和查询场预测。使用统一坐标归一化，并对齐观测与查询掩码。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.encoder.mario_encoder import GeometryEncoder
from onescience.modules.mlp.mario_hypernetwork import HyperNetwork
from onescience.modules.layer.mario_neural_field import ModulatedNeuralField
from onescience.modules.decoder.mario_decoder import MarioDecoder

print("onescience.modules.encoder.mario_encoder.GeometryEncoder", inspect.signature(GeometryEncoder))
print("onescience.modules.encoder.mario_encoder.GeometryEncoder.encode", inspect.signature(GeometryEncoder.encode))
print("onescience.modules.mlp.mario_hypernetwork.HyperNetwork", inspect.signature(HyperNetwork))
print("onescience.modules.mlp.mario_hypernetwork.HyperNetwork.forward", inspect.signature(HyperNetwork.forward))
print("onescience.modules.layer.mario_neural_field.ModulatedNeuralField", inspect.signature(ModulatedNeuralField))
print("onescience.modules.layer.mario_neural_field.ModulatedNeuralField.forward", inspect.signature(ModulatedNeuralField.forward))
print("onescience.modules.decoder.mario_decoder.MarioDecoder", inspect.signature(MarioDecoder))
print("onescience.modules.decoder.mario_decoder.MarioDecoder.forward", inspect.signature(MarioDecoder.forward))
PY
```

# input_schema

GeometryEncoder 消费几何，HyperNetwork 和 ModulatedNeuralField 使用配套上下文及坐标，MarioDecoder 的查询点使用同一归一化约定。

# runtime_interfaces

几何编码路径先获得潜在表示，再由条件场和解码器查询物理量。masked_mse 与 masked_channel_mse 消费有效区和目标。

- `modules.encoder.mario_encoder.GeometryEncoder` 的调用边界为 `encode(self, coords: Tensor, sdf: Tensor, mask: Tensor | None=None, *, steps: int=3, inner_lr: float=0.1, create_graph: bool=False)`。`src/onescience/modules/encoder/mario_encoder.py:14`
- `modules.mlp.mario_hypernetwork.HyperNetwork` 的调用边界为 `forward(self, condition: Tensor)`。`src/onescience/modules/mlp/mario_hypernetwork.py:8`
- `modules.layer.mario_neural_field.ModulatedNeuralField` 的调用边界为 `forward(self, x: Tensor, condition: Tensor)`。`src/onescience/modules/layer/mario_neural_field.py:12`
- `modules.decoder.mario_decoder.MarioDecoder` 的调用边界为 `forward(self, local_x: Tensor, condition: Tensor)`。`src/onescience/modules/decoder/mario_decoder.py:10`

# main_functions

FourierFeatures 构造坐标特征，超网络调节神经场，解码端读取对应查询点的值。

# execution_resources

需要 PyTorch，实际模型需同一方案的 geometry 和 decoder 配置及权重。查询点数量和潜在宽度主导单次内存。

# operation_limits

几何和查询坐标的轴序变化要一起处理。掩码应覆盖正确的有效点，测试误差保持相同查询集合。

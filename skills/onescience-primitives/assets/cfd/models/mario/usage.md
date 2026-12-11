# launch

MARIO 的推理脚本连接几何编码、超网络和解码。组装时让查询坐标、几何输入和有效掩码共用同一坐标系。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.encoder.mario_encoder import GeometryEncoder
from onescience.modules.mlp.mario_hypernetwork import HyperNetwork
from onescience.modules.decoder.mario_decoder import MarioDecoder

print("onescience.modules.encoder.mario_encoder.GeometryEncoder", inspect.signature(GeometryEncoder))
print("onescience.modules.encoder.mario_encoder.GeometryEncoder.encode", inspect.signature(GeometryEncoder.encode))
print("onescience.modules.mlp.mario_hypernetwork.HyperNetwork", inspect.signature(HyperNetwork))
print("onescience.modules.mlp.mario_hypernetwork.HyperNetwork.forward", inspect.signature(HyperNetwork.forward))
print("onescience.modules.decoder.mario_decoder.MarioDecoder", inspect.signature(MarioDecoder))
print("onescience.modules.decoder.mario_decoder.MarioDecoder.forward", inspect.signature(MarioDecoder.forward))
PY
```

评估脚本从配置读取几何和已训练检查点，并可指定 split 与样本数。 下列命令从 OneScience 源码根目录执行。

```sh
cd examples/cfd/MARIO
python evaluate.py --help
```

# input_schema

同一几何案例的边界、空间坐标、潜在编码和查询点遵循配套坐标系。误差计算使用对应有效区掩码。

# runtime_interfaces

由示例构造 GeometryEncoder 和 MarioDecoder。HyperNetwork 用几何或条件输入生成参数，查询网格由神经场读出。

- `modules.encoder.mario_encoder.GeometryEncoder` 的调用边界为 `encode(self, coords: Tensor, sdf: Tensor, mask: Tensor | None=None, *, steps: int=3, inner_lr: float=0.1, create_graph: bool=False)`。`src/onescience/modules/encoder/mario_encoder.py:14`
- `modules.mlp.mario_hypernetwork.HyperNetwork` 的调用边界为 `forward(self, condition: Tensor)`。`src/onescience/modules/mlp/mario_hypernetwork.py:8`
- `modules.decoder.mario_decoder.MarioDecoder` 的调用边界为 `forward(self, local_x: Tensor, condition: Tensor)`。`src/onescience/modules/decoder/mario_decoder.py:10`

# main_functions

按 geometry 与 decoder 阶段管理各自权重。masked_mse 等将有效位置的场值误差与无效区域分开。

# execution_resources

需要 PyTorch、AirfRANS 数据及两阶段权重或匹配的配置。推理成本随查询点数量和神经场宽度增长。

# operation_limits

更换几何归一化需重新核对查询坐标。数据划分和权重阶段错配时应先核对配置及实际加载的文件。

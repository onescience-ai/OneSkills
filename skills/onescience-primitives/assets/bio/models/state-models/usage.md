# launch

状态嵌入与表达转移采用不同输入。前者需要 token 表征和 mask，后者使用配套批字典和对照。比较结果时先对齐基因空间及对照分组。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.state.embedding.model import StateEmbeddingModel
from onescience.models.state.transition.implementations.state_transition import StateTransitionPerturbationModel

print("onescience.models.state.embedding.model.StateEmbeddingModel", inspect.signature(StateEmbeddingModel))
print("onescience.models.state.embedding.model.StateEmbeddingModel.forward", inspect.signature(StateEmbeddingModel.forward))
print("onescience.models.state.transition.implementations.state_transition.StateTransitionPerturbationModel", inspect.signature(StateTransitionPerturbationModel))
print("onescience.models.state.transition.implementations.state_transition.StateTransitionPerturbationModel.forward", inspect.signature(StateTransitionPerturbationModel.forward))
PY
```

# input_schema

嵌入入口接收 src 和 mask，可带 counts 或数据集标号。表达转移入口使用包含对照及条件表示的 batch 字典。

# runtime_interfaces

StateEmbeddingModel.forward 读出细胞表示。StateTransitionPerturbationModel.forward/predict_step 对应表达响应评估，按配置解释基因或潜在空间输出。

- `models.state.embedding.model.StateEmbeddingModel` 的调用边界为 `forward(self, src: Tensor, mask: Tensor, counts=None, dataset_nums=None)`。`src/onescience/models/state/embedding/model.py:56`
- `models.state.transition.implementations.state_transition.StateTransitionPerturbationModel` 的调用边界为 `forward(self, batch: dict, padded=True)`。`src/onescience/models/state/transition/implementations/state_transition.py:99`

# main_functions

状态嵌入在有效 token 上聚合；转移阶段结合基线与条件表示，predict_step 返回评估入口对象。

# execution_resources

需要 Lightning、PyTorch、配套基因空间和 checkpoint。按训练数据预处理对齐表达编码与分组信息。

# operation_limits

嵌入 mask 与转移的批字典应分别检查。对照选择、输出基因映射及测试划分不同会改变比较口径。

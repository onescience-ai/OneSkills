# launch

GeneformerMultiTask 由 Geneformer 骨干和任务头组成。批数据应提供基因 token 和 attention_mask，有监督评估时由任务头使用对应标签。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.geneformer.mtl.model import GeneformerMultiTask
from onescience.models.geneformer.mtl.model import AttentionPool

print("onescience.models.geneformer.mtl.model.GeneformerMultiTask", inspect.signature(GeneformerMultiTask))
print("onescience.models.geneformer.mtl.model.GeneformerMultiTask.forward", inspect.signature(GeneformerMultiTask.forward))
print("onescience.models.geneformer.mtl.model.AttentionPool", inspect.signature(AttentionPool))
print("onescience.models.geneformer.mtl.model.AttentionPool.forward", inspect.signature(AttentionPool.forward))
PY
```

# input_schema

input_ids 和 attention_mask 共用细胞×token 布局。可选 labels 按任务头的标签命名与编码提供，使用骨干训练时的词表。

# runtime_interfaces

GeneformerMultiTask.forward 先得到 token 表征再池化。输出由任务配置提供分类或回归结果，带标签时包含相应损失。

- `models.geneformer.mtl.model.GeneformerMultiTask` 的调用边界为 `forward(self, input_ids, attention_mask, labels=None)`。`src/onescience/models/geneformer/mtl/model.py:27`
- `models.geneformer.mtl.model.AttentionPool` 的调用边界为 `forward(self, hidden_states, attention_mask=None)`。`src/onescience/models/geneformer/mtl/model.py:6`

# main_functions

AttentionPool 用有效 token 限制聚合，任务头在细胞级表示上读出。

# execution_resources

需要兼容的 transformers、PyTorch、模型目录及基因词表。batch 内 token 长度和骨干层数决定资源，长序列按模型上限处理。

# operation_limits

基因 ID、标签顺序或 padding 掩码错配会破坏评估。按供体等组别做切分，并复核不同任务在输出字典的键。

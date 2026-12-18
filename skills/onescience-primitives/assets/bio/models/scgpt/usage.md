# launch

包内训练和评估接口位于 `onescience.utils.scgpt.trainer`，分别为 `train` 和 `evaluate`。

先核对模型目录和词表的加载接口。普通单细胞和多组学入口的表达值、padding mask 和批次字段按各自版本准备。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.scgpt.loading import load_model_and_vocab
from onescience.models.scgpt.model import TransformerModel
from onescience.models.scgpt.multiomic_model import MultiOmicTransformerModel

print("onescience.models.scgpt.loading.load_model_and_vocab", inspect.signature(load_model_and_vocab))
print("onescience.models.scgpt.model.TransformerModel", inspect.signature(TransformerModel))
print("onescience.models.scgpt.model.TransformerModel.forward", inspect.signature(TransformerModel.forward))
print("onescience.models.scgpt.multiomic_model.MultiOmicTransformerModel", inspect.signature(MultiOmicTransformerModel))
print("onescience.models.scgpt.multiomic_model.MultiOmicTransformerModel.forward", inspect.signature(MultiOmicTransformerModel.forward))
PY
```

# input_schema

src 为基因 token，values 为配套的表达量，src_key_padding_mask 指定 padding。批标签和多组学字段由所选模型头决定。

# runtime_interfaces

load_model_and_vocab 检查模型目录并恢复词表。TransformerModel.forward 按开关读出表达、细胞表示或任务头；MultiOmicTransformerModel 对应多模态数据。

- `models.scgpt.loading.load_model_and_vocab` 的调用边界为 `model_dir`、`n_cls`、`device`、`use_fast_transformer`、`dropout`、`do_mvc`、`strict`、`load_weights` 等项。`src/onescience/models/scgpt/loading.py:37`
- `models.scgpt.model.TransformerModel` 的调用边界为 `src`、`values`、`src_key_padding_mask`、`batch_labels`、`CLS`、`CCE`、`MVC`、`ECS` 等项。`src/onescience/models/scgpt/model.py:21`
- `models.scgpt.multiomic_model.MultiOmicTransformerModel` 的调用边界为 `src`、`values`、`src_key_padding_mask`、`batch_labels`、`CLS`、`CCE`、`MVC`、`ECS` 等项。`src/onescience/models/scgpt/multiomic_model.py:21`

# main_functions

GeneEncoder 与表达值编码共同形成 token 表征。骨干更新表征，再由表达、细胞和任务读出消费。

# execution_resources

需 PyTorch、AnnData 和与权重相容的运行配置。词表、表达归一化、最大序列长度及可选注意力后端须匹配。

# operation_limits

padding、未知基因与缺失表达值的编码要按模型目录处理。按实际启用的输出键评估任务，并保留批次及基因位置。

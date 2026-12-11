# launch

这些子模块由 Boltz2 按配置组合。用签名确认嵌入、主干和质量头的边界，分析已有预测时将局部与成对质量字段分别对照 token 轴。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.block.boltztrunkv2 import InputEmbedder
from onescience.modules.pairformer.boltzpairformer import PairformerModule
from onescience.modules.head.boltzconfidencev2 import ConfidenceModule

print("onescience.modules.block.boltztrunkv2.InputEmbedder", inspect.signature(InputEmbedder))
print("onescience.modules.block.boltztrunkv2.InputEmbedder.forward", inspect.signature(InputEmbedder.forward))
print("onescience.modules.pairformer.boltzpairformer.PairformerModule", inspect.signature(PairformerModule))
print("onescience.modules.pairformer.boltzpairformer.PairformerModule.forward", inspect.signature(PairformerModule.forward))
print("onescience.modules.head.boltzconfidencev2.ConfidenceModule", inspect.signature(ConfidenceModule))
print("onescience.modules.head.boltzconfidencev2.ConfidenceModule.forward", inspect.signature(ConfidenceModule.forward))
PY
```

# input_schema

区分按原子、token、比对和 token 对组织的表示。输出审查时把有效位置定义与既有候选的 token 或原子索引一起保留。

# runtime_interfaces

InputEmbedder、PairformerModule 和 ConfidenceModule 由完整模型管理。前者提供输入表示，主干更新单体和成对表示，质量头的输出按版本和候选解释。

- `modules.block.boltztrunkv2.InputEmbedder` 的调用边界为 `forward(self, feats: dict[str, Tensor], affinity: bool=False)`。`src/onescience/modules/block/boltztrunkv2.py:68`
- `modules.pairformer.boltzpairformer.PairformerModule` 的调用边界为 `forward(self, s: Tensor, z: Tensor, mask: Tensor, pair_mask: Tensor, use_kernels: bool=False)`。`src/onescience/modules/pairformer/boltzpairformer.py:116`
- `modules.head.boltzconfidencev2.ConfidenceModule` 的调用边界为 `forward(self, s_inputs, s, z, x_pred, feats, pred_distogram_logits, multiplicity=1, run_sequentially=False, use_kernels: bool=False)`。`src/onescience/modules/head/boltzconfidencev2.py:16`

# main_functions

整理已有结果时结合 Pairformer 更新后的 s/z、候选坐标及局部或成对质量字段。v1/v2 同名层应由导入模块和父模型版本辨识。

# execution_resources

类定义涉及 PyTorch 与所属 Boltz 构建的依赖。成对轴开销随 token 数平方增长；解析保存结果只需要对应字段、版本和候选索引。

# operation_limits

候选质量张量与结构坐标粒度不同。同名类、同形状张量也应核对版本和轴含义，不能把模型评分当成独立结构验证。

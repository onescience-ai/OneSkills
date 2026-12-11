# launch

两版模型由各自的 Lightning 入口管理。forward 返回模型内部字典，predict_step 包装 coords、masks 及模型头输出。读已有预测时先检查版本和 exception，原子轴用 masks 校验，Boltz2 的 token_masks 对应 token 轴。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.models.boltz.boltz1 import Boltz1
from onescience.models.boltz.boltz2 import Boltz2

print("onescience.models.boltz.boltz1.Boltz1", inspect.signature(Boltz1))
print("onescience.models.boltz.boltz1.Boltz1.forward", inspect.signature(Boltz1.forward))
print("onescience.models.boltz.boltz2.Boltz2", inspect.signature(Boltz2))
print("onescience.models.boltz.boltz2.Boltz2.forward", inspect.signature(Boltz2.forward))
PY
```

# input_schema

已保存预测要区分原子、token 和 token 对。masks 对应 coords 的原子轴，Boltz2 的 token_masks 对应 s 的 token 轴，z 的两条 token 轴要同时对齐。

# runtime_interfaces

forward 的模型内字典包含 s、z、pdistogram；predict_step 将 sample_atom_coords 写为 coords。异常批次可只返回 exception 标记。

| 输出接口 | 坐标键 | 掩码与质量信息 |
| --- | --- | --- |
| 模型 forward | sample_atom_coords | s/z 为 token 级与成对表示，pdistogram 为距离分箱 |
| Lightning predict_step | coords | masks 在原子轴，Boltz2 可另有 token_masks |
| 异常批次 | 空缺 | 先检查 exception，再决定是否读取其它字段 |

- `models.boltz.boltz1.Boltz1` 的调用边界为 `feats`、`recycling_steps`、`num_sampling_steps`、`multiplicity_diffusion_train`、`diffusion_samples`、`max_parallel_samples`、`run_confidence_sequentially`。`src/onescience/models/boltz/boltz1.py:37`
- `models.boltz.boltz2.Boltz2` 的调用边界为 `feats`、`recycling_steps`、`num_sampling_steps`、`multiplicity_diffusion_train`、`diffusion_samples`、`max_parallel_samples`、`run_confidence_sequentially`。`src/onescience/models/boltz/boltz2.py:39`

# main_functions

Pairformer 更新 s、z，距离头读出成对分箱。候选质量头按版本和配置提供局部或成对指标；后处理应随候选保留其掩码和样本归属。

# execution_resources

导入模型类需要 PyTorch、PyTorch Lightning 和对应版本的依赖。读取已有预测所需的是输出格式、版本与掩码元信息。成对表示空间随 token 数平方增长。

# operation_limits

先处理 exception，再读坐标。按实际出现的字段解释 pLDDT、PAE、PDE 和聚合量，缺字段需回查头配置，文件中的模型质量统计与独立证据分开报告。

- 保留候选到原始样本的索引。若后处理做筛选或重排，坐标、掩码、排名及质量张量应使用同一候选索引，不可按字段分别排序。

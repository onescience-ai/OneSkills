# component_info

Boltz 1 和 2 的结构模型组件构成表征、结构更新和质量估计子系统。

实现入口包括 `AttentionPairBias`, `AttentionPairBias`, `TriangleAttention`, `Linear`, `LayerNorm`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

从版本对应的定义识别组件在模型中的职责，核对字段和掩码的解释。

# input_schema

结构模型内部的单体、成对、原子或比对表示。

# output_schema

同一版本的更新表征、结构状态或质量估计。

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

# key_dependencies

相关源码可见外部导入 `einops`、`einx`、`fairscale`、`numpy`、`torch`。

OneScience 内部导入包括 `onescience.datapipes.boltz`、`onescience.modules.attention`、`onescience.modules.block`、`onescience.modules.diffusion`、`onescience.modules.embedding`、`onescience.modules.layer`、`onescience.modules.linear`、`onescience.modules.loss`、`onescience.modules.mlp`、`onescience.modules.msa`、`onescience.modules.pairformer`、`onescience.modules.potential`、`onescience.modules.transformer`、`onescience.utils.boltz`。

# usage_and_risks

按所属版本理解特征与评分字段。组件组织用于定位源码和判读模型内部结果。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.components.boltz-components`。

- `src/onescience/modules/attention/boltzattention.py`
- `src/onescience/modules/attention/boltzattentionv2.py`
- `src/onescience/modules/attention/boltztriangularattention.py`
- `src/onescience/modules/attention/boltztriangularprimitives.py`
- `src/onescience/modules/attention/boltztriangularutils.py`
- `src/onescience/modules/block/boltzatom.py`
- `src/onescience/modules/block/boltzatomv2.py`
- `src/onescience/modules/block/boltztrunk.py`
- `src/onescience/modules/block/boltztrunkv2.py`
- `src/onescience/modules/diffusion/boltzdiffusion.py`
- `src/onescience/modules/diffusion/boltzdiffusionconditioning.py`
- `src/onescience/modules/diffusion/boltzdiffusionv2.py`
- `src/onescience/modules/head/boltzaffinity.py`
- `src/onescience/modules/head/boltzconfidence.py`
- `src/onescience/modules/head/boltzconfidencev2.py`
- `src/onescience/modules/layer/boltzdropout.py`
- `src/onescience/modules/loss/boltzbfactor.py`
- `src/onescience/modules/loss/boltzconfidence.py`
- `src/onescience/modules/loss/boltzconfidencev2.py`
- `src/onescience/modules/loss/boltzdiffusionloss.py`
- `src/onescience/modules/loss/boltzdiffusionlossv2.py`
- `src/onescience/modules/loss/boltzdistogram.py`
- `src/onescience/modules/loss/boltzdistogramv2.py`
- `src/onescience/modules/mlp/boltzswiglu.py`
- `src/onescience/modules/msa/boltzouterproductmean.py`
- `src/onescience/modules/msa/boltzpairweightedaveraging.py`
- `src/onescience/modules/pairformer/boltzpairformer.py`
- `src/onescience/modules/pairformer/boltztriangularmult.py`
- `src/onescience/modules/potential/boltzpotential.py`
- `src/onescience/modules/potential/boltzschedule.py`
- `src/onescience/modules/transformer/boltztransformer.py`
- `src/onescience/modules/transformer/boltztransformerv2.py`
- `src/onescience/modules/transformer/boltztransition.py`

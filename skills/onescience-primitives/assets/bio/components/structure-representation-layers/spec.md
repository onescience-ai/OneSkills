# component_info

维护分子结构表征用的刚体几何、掩码、成对特征和注意力层。

实现入口包括 `BackboneBuilder`, `Quaternion2RotMat`, `Distogram`, `FAPE`, `LDDTLoss`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

按消费模型核对表征、掩码和坐标系，比较同一结构在等价坐标表示下的结果。

# input_schema

结构模型的坐标及刚体、序列、成对特征或有效位置。

# output_schema

几何变换、结构表征或相应度量。

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.registry`。

# usage_and_risks

表征维度、坐标系和掩码约定随上游模型版本确定。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `bio.components.structure-representation-layers`。

- `src/onescience/modules/layer/layers/reconstruction/Geometry/BackboneBuilder.py`
- `src/onescience/modules/layer/layers/reconstruction/Geometry/Quaternion2RotMat.py`
- `src/onescience/modules/layer/layers/reconstruction/Geometry/RigidTransform.py`
- `src/onescience/modules/layer/layers/reconstruction/Loss/Distogram.py`
- `src/onescience/modules/layer/layers/reconstruction/Loss/FAPE.py`
- `src/onescience/modules/layer/layers/reconstruction/Loss/LDD.py`
- `src/onescience/modules/layer/layers/reconstruction/Mask/Atom14Mapping.py`
- `src/onescience/modules/layer/layers/reconstruction/Mask/AttentionMask.py`
- `src/onescience/modules/layer/layers/reconstruction/Mask/MaskBuilder.py`
- `src/onescience/modules/layer/layers/reconstruction/Pair_Representation/PairBias.py`
- `src/onescience/modules/layer/layers/reconstruction/Pair_Representation/PairUpdata.py`
- `src/onescience/modules/layer/layers/reconstruction/attention/InvariantPointAttention.py`
- `src/onescience/modules/layer/layers/reconstruction/attention/MultiheadAttention.py`
- `src/onescience/modules/layer/layers/reconstruction/attention/TriangleAttention.py`
- `src/onescience/modules/layer/layers/reconstruction/embeding/MSAEmbedding.py`
- `src/onescience/modules/layer/layers/reconstruction/embeding/SequenceEmbedding.py`
- `src/onescience/modules/layer/layers/reconstruction/embeding/TemplateEmbedding.py`

# component_info

多尺度网格处理与按 style 分发。

实现入口包括 `BistrideGraphMessagePassing`, `GraphMessagePassing`, `WeightedEdgeConv`, `OneProcessor`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

保持粗细层级间映射一致，验证下采样后再上采样的索引。

- `BistrideGraphMessagePassing.forward` 调用的对象成员包括 `down_gmps[i]`、`edge_conv.cal_ew`、`edge_conv`、`bottom_gmp`、`unpools[i]`、`up_gmps[i]`。`src/onescience/modules/processor/bistride_processor.py:55`
- `GraphMessagePassing.forward` 调用的对象成员包括 `mlp_edge`、`mlp_node`。`src/onescience/modules/processor/bistride_processor.py:148`
- `OneProcessor.forward` 调用的对象成员包括 `processor`。`src/onescience/modules/processor/oneprocessor.py:29`

# input_schema

图节点、边特征与多尺度图层级。

- `BistrideGraphMessagePassing.forward` 的形参包括 `h`、`m_ids`、`m_gs`、`pos`。`src/onescience/modules/processor/bistride_processor.py:55`
- `GraphMessagePassing.forward` 的形参包括 `x`、`g`、`pos`。`src/onescience/modules/processor/bistride_processor.py:148`
- `WeightedEdgeConv.forward` 的形参包括 `x`、`g`、`ew`、`aggragating`。`src/onescience/modules/processor/bistride_processor.py:203`

# output_schema

经图消息传递处理后的节点或边表示。

- `BistrideGraphMessagePassing.forward` 的源码返回分支包括 `h`。`src/onescience/modules/processor/bistride_processor.py:55`
- `GraphMessagePassing.forward` 的源码返回分支包括 `self.mlp_node(tmp) + x`。`src/onescience/modules/processor/bistride_processor.py:148`
- `WeightedEdgeConv.forward` 的源码返回分支包括 `aggr_out`。`src/onescience/modules/processor/bistride_processor.py:203`
- `OneProcessor.forward` 的源码返回分支包括 `self.processor(*args, **kwargs)`。`src/onescience/modules/processor/oneprocessor.py:29`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `BistrideGraphMessagePassing` 的构造或函数参数包括 `unet_depth`、`latent_dim`、`hidden_layer`、`pos_dim`。`src/onescience/modules/processor/bistride_processor.py:7`
- `GraphMessagePassing` 的构造或函数参数包括 `latent_dim`、`hidden_layer`、`pos_dim`。`src/onescience/modules/processor/bistride_processor.py:100`
- `OneProcessor` 的构造或函数参数包括 `style`。`src/onescience/modules/processor/oneprocessor.py:16`

# key_dependencies

相关源码可见外部导入 `torch`。

OneScience 内部导入包括 `onescience.modules`、`onescience.modules._lazy`。

# usage_and_risks

压缩和恢复使用一致的节点集合、图层级和采样索引。

缺层级或粗细索引时，先重建图数据契约再替换处理器。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `cfd.components.mesh-processor-components`。

- `src/onescience/modules/processor/bistride_processor.py`
- `src/onescience/modules/processor/oneprocessor.py`

# 注意力机制及其设计变体

区分注意力的计算、交互范围、多头结构与高效实现；仅展开本轮本地资料能够支持的机制。

## 注意力计算机制

### 缩放点积注意力

缩放点积注意力计算 Q 与 K 的矩阵乘积，按键维度的平方根等尺度缩放后加上允许的偏置或掩码，再经 softmax 形成对 V 的权重。Q/K 决定相关性，V 承载被组合的信息，三者可以来自同一表示或不同输入。对长度分别为 L 与 S 的输入，位置交互张量随 L×S 增长，特征投影和激活也计入总体成本。 [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

## 注意力交互方式

### 自注意力

自注意力的 Q、K 和 V 来自同一个序列或元素集合，使每个元素按内容聚合允许位置的信息。去掉顺序信息且使用对称的连接规则时，内容交互本身不定义序列顺序；位置表达和结构掩码承担这部分职责。输出保留查询侧位置，对不同任务需要的可见范围还可进一步限制。 [PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

### 交叉注意力

交叉注意力以一侧输入形成 Q，另一侧形成 K/V，使查询在外部表示中选择和聚合信息。两侧长度可以不同，复杂度也由两侧长度的乘积决定；它适合作为编码器-解码器或多分支交互接口。两侧的形状与投影兼容不代表语义已对齐，输入可用性及任务关系仍限定这种结构的意义。 [PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026) [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

### 因果注意力

因果注意力通过连接限制使当前位置无法访问未来，支持以过去为条件的自回归计算。训练时可并行计算多位置目标，但各位置的可见信息仍须与生成时相容。掩码的真假值语义和接口提示在不同函数间可能不同，本地实现说明只证明相应版本的接口行为。 [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767)

## 多头与输出设计

### 多头注意力

多头将 Q/K/V 投影到多个子空间分别形成关系，再合并和映射输出。总嵌入维度固定时，更多头通常意味着每头更小的维度，头数与容量并非单调等同。PyTorch 的相应实现要求总维度能够被头数整除，说明结构选择还具有形状兼容约束；MQA/GQA 的具体实现本轮未由本地原始来源核验。 [PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026)

## 注意力范围设计

### 全局范围

全局连接允许每个查询直接访问全部允许的键，不需要通过多层局部传播才连接远处信息。它提供灵活的直接交互，也生成随位置数增长的计算。全局范围可以与因果限制组合，而全局连接本身不保证模型学到所有有效长程关系。 [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

### 局部与结构化范围

局部窗口、图邻接或其他结构可以约束信息路径，使交互形式匹配数据的邻近关系。跨窗口连接、全局节点或多层传播是扩展覆盖的不同方式。稠密张量上添加掩码只是数学约束，实际稀疏计算需要利用连接结构的内核与布局；现有资料不支持给所有模式相同的复杂度收益。 [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039) [本地参考：图消息构造与聚合](../../../tools/torch_geometric/references/message_passing.md) [本地参考：已存多尺度与条件生成综述](../../../../climate/training/model-design/knowledge.md)

## 高效注意力实现

### 融合与 FlashAttention 类实现

高效融合实现通过分块和中间量管理组织同一注意力计算，减少内存往返或驻留。它与改变相关性函数的线性注意力、限制交互边的稀疏注意力处于不同层次。PyTorch 2.2.2 的 SDPA 描述多种可选后端及其输入限制，数学等价也允许浮点归约顺序差异，不能直接作为所有设备的数值逐位或速度保证。 [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

## 参考来源

- [PyTorch 2.2.2：缩放点积注意力与高效实现](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/functional.py#L4935-L5039)

- [PyTorch 2.2.2：多头注意力](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/activation.py#L906-L1026)

- [既有模型设计知识所引的架构与适配资料](https://arxiv.org/abs/1706.03762)

- [PyTorch 2.2.2：Transformer 结构与残差](https://github.com/pytorch/pytorch/blob/v2.2.2/torch/nn/modules/transformer.py#L477-L767)

- [本地参考：图消息构造与聚合](../../../tools/torch_geometric/references/message_passing.md)

- [本地参考：已存多尺度与条件生成综述](../../../../climate/training/model-design/knowledge.md)


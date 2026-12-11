# description

FIGConvUNet 将点特征投影到多个因式分解的隐式网格，用二维卷积与网格间通信处理后再映回点。

# when_to_use

点云覆盖有限物理空间且希望使用因式分解网格建模时使用。点级和图级目标应分别提供监督。

# inputs

点坐标 vertices 和可选对齐的点特征 features，坐标须匹配构造的网格包围盒。

`FIGConvUNet.forward` 的形参包括 `vertices`、`features`。`src/onescience/models/figconvnet/figconvunet.py:351`

# outputs

forward 实际返回点级特征和 drag_pred 二元组。

`FIGConvUNet.forward` 的源码返回分支包括 元组 `(out_point_features.features, drag_pred)`。`src/onescience/models/figconvnet/figconvunet.py:351`

# procedure

1. 记录坐标系、网格或节点布局、场通道的物理单位以及边界条件。
2. 按物理空间选择网格格式，检查无 features 的默认嵌入和显式 features 两条入口，验证点顺序及汇总头。
3. 输入包含原始顶点和可选对齐的 features。检查点预测行数与顶点相等，按配置读取 drag_pred。

# constraints

保留物理坐标范围、网格格式和采样关系。forward 返回 (点特征, drag_pred)，即使类型注解只标注 Tensor。无输入点特征时从 vertices 构造。

- `FIGConvUNet` 构造阶段断言 `isinstance(pooling_layers, list)`。`src/onescience/models/figconvnet/figconvunet.py:107`
- `FIGConvUNet` 构造阶段断言 `layer <= num_levels`。`src/onescience/models/figconvnet/figconvunet.py:107`

# next_phase_recommendation

更换包围盒、网格内存布局或采样方式后，优先检查落在边界外的点以及点到网格索引。

# fallback

若离散布局或边界处理出现差异，回到单个小网格或已知解析结果，逐轴核对布局和单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`FIGConvUNet.forward` 的形参包括 `vertices`、`features`。`src/onescience/models/figconvnet/figconvunet.py:351`

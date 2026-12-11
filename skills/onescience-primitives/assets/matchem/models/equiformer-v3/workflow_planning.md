# description

在原子图上以等变球谐特征与邻域注意力求解原子体系属性，另有 DeNS 构型去噪变体。

# when_to_use

有原子类型、邻域与周期几何时选原子图模型。DeNS 的去噪目标随任务配置另行解释。

# inputs

原子图与几何，周期分支需晶胞及图构建相关信息。

`EquiformerV3_OC.forward` 的形参包括 `data`。`src/onescience/models/equiformer_v3/equiformer_v3.py:671`

# outputs

原子体系属性，输出字段随配置与任务头变化。

`EquiformerV3_OC.forward` 的源码返回分支包括 `outputs`。`src/onescience/models/equiformer_v3/equiformer_v3.py:671`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 确认图的截断和周期偏移，分开验证普通属性预测与 DeNS 的去噪分支。
3. 在同一构型的平移或旋转输入上检验所需标量和向量输出。单独检查 DeNS 与正常预测分支。

# constraints

原子图的晶胞、周期偏移、距离截断和元素类型须与任务匹配。DeNS 的噪声训练分支与普通属性预测分支分别解释。

- `EquiformerV3_OC` 构造阶段断言 `len(self.gradient_checkpointing_block_list) == self.num_layers`。`src/onescience/models/equiformer_v3/equiformer_v3.py:51`

# next_phase_recommendation

改截断或球谐阶数时重新构建图并检查表示维；改 DeNS 任务时保持保留的物理输出键清晰。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`EquiformerV3_OC.forward` 的形参包括 `data`。`src/onescience/models/equiformer_v3/equiformer_v3.py:671`

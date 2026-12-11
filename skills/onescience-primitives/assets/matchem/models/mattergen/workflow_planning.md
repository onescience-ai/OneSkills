# description

CrystalGenerator 编排周期晶体扩散生成，GemNetT 去噪器处理晶体结构，adapter 接入性质条件。

# when_to_use

在周期晶体生成任务中使用，与所需性质条件匹配的模型和设置应成套选择。

# inputs

晶体生成配置与可选性质条件。

`CrystalGenerator.generate` 的形参包括 `batch_size`、`num_batches`、`target_compositions_dict`、`output_dir`。`src/onescience/models/mattergen/generator.py:351`

# outputs

CrystalGenerator.generate 返回生成结构集合。

`CrystalGenerator.generate` 的源码返回分支包括 `generated_structures`。`src/onescience/models/mattergen/generator.py:351`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 用同一权重和条件配置生成样本，再检查晶胞、最短距离和性质覆盖范围。
3. 对生成结构检查晶胞、组成和最小周期距离。评价性质需要相应独立计算。

# constraints

每套权重和采样配置规定支持的条件。核对生成结构的晶胞、周期性和有效性。

- `CrystalGenerator.generate` 断言 `batch_size is not None`。`src/onescience/models/mattergen/generator.py:351`
- `CrystalGenerator.generate` 断言 `num_batches is not None`。`src/onescience/models/mattergen/generator.py:351`
- `GemNetTAdapter` 构造阶段断言 `all([k not in self.property_embeddings.keys() for k in self.property_embeddings_adapt.keys()])`。`src/onescience/models/mattergen/adapter.py:20`

# next_phase_recommendation

改变性质条件时核对权重支持的条件字段和归一化。结果按独立的有效结构标准验收。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`CrystalGenerator.generate` 的形参包括 `batch_size`、`num_batches`、`target_compositions_dict`、`output_dir`。`src/onescience/models/mattergen/generator.py:351`

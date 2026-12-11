# description

eSEN 系列采用 SO(3) 等变骨干，为原子能量、力和应力提供不同头，并有 DeNS 变体。

# when_to_use

能量、力和应力需求决定使用哪一个头。验证导数路径时检查模型是否同时启用了对应头。

# inputs

原子图字典及周期几何。输出头接收等变骨干表征。

`eSEN_Backbone.forward` `data_dict` 中直接读取 `atomic_numbers`、`pos`、`natoms`、`batch`、`cell`、`nedges`、`cell_offsets`、`edge_index`、`atomic_numbers_full`、`batch_full`。`src/onescience/models/esen/esen.py:230`

# outputs

骨干提供原子表征。头可返回能量、力及所选应力输出。

`eSEN_Backbone.forward` 的源码返回分支包括 `out`。`src/onescience/models/esen/esen.py:230`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 按任务选择能量头、联合 EFS 头或独立力头，分别校验梯度关系与单位。
3. 比较目标单位和应力定义，核对每原子力及按图聚合能量；梯度型头可与有限差分对照。

# constraints

选头时检查力由能量梯度还是独立头给出。周期体系核对图偏移、单位与应力定义。

- `eSEN_DeNS_Backbone.forward` 断言 `hasattr(data_dict, 'forces')`。`src/onescience/models/esen/esen_dens.py:237`

# next_phase_recommendation

修改任务头后检查图字段、模型读出和梯度开关。使用 DeNS 分支时与常规模型分开评估。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`eSEN_Backbone.forward` `data_dict` 中直接读取 `atomic_numbers`、`pos`、`natoms`、`batch`、`cell`、`nedges`、`cell_offsets`、`edge_index`、`atomic_numbers_full`、`batch_full`。`src/onescience/models/esen/esen.py:230`

# description

Anemoi AIFS 包装模型接受归一化的 (B,T,G,V) 或 (B,T,E,G,V) 输入，G 为网格点轴，输出包含 E 或压去大小为 1 的 E。

# when_to_use

使用 Anemoi AIFS 的网格和匹配配置执行确定性天气预报。批内集合场需确认输出是否保留成员轴。

# inputs

归一化张量 (B,T,G,V) 或 (B,T,E,G,V)，其中 G 是模型网格点数。

`AIFS.forward` 的形参包括 `x`。`src/onescience/models/aifs/aifs.py:496`

# outputs

输出为 (B,G,V_out) 或 (B,E,G,V_out)，单成员 E 会压去。

`AIFS.forward` 的源码返回分支包括 `out`。`src/onescience/models/aifs/aifs.py:496`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先用预训练配置核对输入变量顺序和可用网格，再验证一个预报步和变量映射。
3. 分别检查 G、V_in、V_out 和格点索引顺序。用 E=1 和 E>1 样例区分两种返回形状。

# constraints

输入布局和变量顺序随 Anemoi 模型及配套数据处理配置确定。核对权重依赖和 CPU/GPU 后端。

- `AIFS` 构造阶段条件 `not checkpoint_path` 成立时抛出 `ValueError`。`src/onescience/models/aifs/aifs.py:110`
- `AIFS` 构造阶段条件 `not os.path.exists(checkpoint_path)` 成立时抛出 `FileNotFoundError`。`src/onescience/models/aifs/aifs.py:110`

# next_phase_recommendation

更换数据集前核对变量映射和图。单成员输出需要统一 rank 时在调用方完成形状适配。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`AIFS.forward` 的形参包括 `x`。`src/onescience/models/aifs/aifs.py:496`

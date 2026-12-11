# architecture_overview

Anemoi AIFS 包装模型接受归一化的 (B,T,G,V) 或 (B,T,E,G,V) 输入，G 为网格点轴，输出包含 E 或压去大小为 1 的 E。

使用 Anemoi AIFS 的网格和匹配配置执行确定性天气预报。批内集合场需确认输出是否保留成员轴。

# parameter_scale

由 Anemoi 配置、历史步数与格点数决定调用规模。

- `AIFS` 的构造或函数参数包括 `checkpoint_path=None`、`device='cuda'`、`pretrained=False`。`src/onescience/models/aifs/aifs.py:110`

# architecture_structure

输入经 OneScience 包装交给 Anemoi 图模型，后者执行编码、图处理与解码。

# input_schema

归一化张量 (B,T,G,V) 或 (B,T,E,G,V)，其中 G 是模型网格点数。

- `AIFS.forward` 的形参包括 `x`。`src/onescience/models/aifs/aifs.py:496`
- `AIFS.predict` 的形参包括 `x`。`src/onescience/models/aifs/aifs.py:529`

# output_schema

输出为 (B,G,V_out) 或 (B,E,G,V_out)，单成员 E 会压去。

- `AIFS.forward` 的源码返回分支包括 `out`。`src/onescience/models/aifs/aifs.py:496`
- `AIFS.predict` 的源码返回分支包括 `out.float()`。`src/onescience/models/aifs/aifs.py:529`

# shape_transformations

四维输入增加单成员轴变为五维。输出的成员轴长度为 1 时进行 squeeze。

- `AIFS.forward` 中 `x` 取 `x.unsqueeze(2)`，`out` 取 `out.squeeze(1)`。`src/onescience/models/aifs/aifs.py:496`

# key_dependencies

相关源码可见外部导入 `numpy`、`torch`。

OneScience 内部导入包括 `onescience.models.meta`。

# common_modification_points

更换数据集前核对变量映射和图。单成员输出需要统一 rank 时在调用方完成形状适配。

- `AIFS.forward` 调用的对象成员包括 `_model`。`src/onescience/models/aifs/aifs.py:496`
- `AIFS.predict` 调用的对象成员包括 `forward`。`src/onescience/models/aifs/aifs.py:529`

# implementation_risks

输入布局和变量顺序随 Anemoi 模型及配套数据处理配置确定。核对权重依赖和 CPU/GPU 后端。

- `AIFS` 构造阶段条件 `not checkpoint_path` 成立时抛出 `ValueError`。`src/onescience/models/aifs/aifs.py:110`
- `AIFS` 构造阶段条件 `not os.path.exists(checkpoint_path)` 成立时抛出 `FileNotFoundError`。`src/onescience/models/aifs/aifs.py:110`

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.models.aifs`。

- `src/onescience/models/aifs/aifs.py`

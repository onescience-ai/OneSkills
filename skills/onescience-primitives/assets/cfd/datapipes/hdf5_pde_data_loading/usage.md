# 读取、切片与验收

1. 用 h5py 只读检查 Dataset 路径、shape、dtype、chunks 和相关坐标。使用已确认的字段清单选变量。对于共网格多变量输入，检查维度长度、采样时刻、坐标及轨迹 ID 对齐后再堆叠。
2. 按内存预算在 Dataset 上切出所需样本和时空范围，再按模型接口转轴。分批读取也需要评估最终聚合占用，按需保持懒读取。分块大小由文件布局、读取方式和实测选择。
3. 对正步幅，预分配长度使用 `len(range(*slice(start, stop, step).indices(size)))` 或首块实际 shape。轴长 5、步幅 2 从索引 0 开始会取 0、2、4。对坐标采用同一索引。需要保留陡变或守恒量时，由任务约束决定是否使用抽点或其他重采样方法。
4. 从样本划分清单派生输入历史窗口、预测目标和物理网格。目标可能是预测区间或完整轨迹，以训练损失接口为准。缺少物理坐标时保留缺口并请求数据契约。使用归一化索引坐标需要任务明确支持。

用一份带可区分通道值和坐标的 HDF5 夹具同时检查输出 shape、轴序、坐标、样本归属和输入目标范围。对多变量数据再加入同 shape 但坐标或轨迹不一致的反例。

[OpenScience 加载与窗口示例](https://github.com/synthetic-sciences/openscience/blob/fea7c5e8c5b710069a765cb07fbfea844440fb6b/backend/cli/skills/data-engineering/hdf5-pde-data-loading/SKILL.md#L41) · [h5py 切片与分块](https://github.com/h5py/h5py/blob/3.14.0/docs/high/dataset.rst)

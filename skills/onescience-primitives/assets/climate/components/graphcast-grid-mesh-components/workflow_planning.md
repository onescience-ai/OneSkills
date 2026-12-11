# description

GraphCast 的球面网格、图连接、插值或权重与气象张量工具。

# when_to_use

将经纬度格点、球面网格层级和边作为一套模型依赖。合并球面网格前保证细层保留粗层顶点前缀。

# inputs

经纬网格和球面三角网格的层级及连接信息。

`create_graph` 的形参包括 `src`、`dst`、`to_bidirected`、`add_self_loop`、`dtype`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`

# outputs

双向连边、几何特征、插值关系或数据转化结果。

`create_graph` 的源码返回分支包括 `graph`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`

# procedure

1. 固定经纬度、变量顺序、时间步长、掩码和归一化。若目标为集合预报，另外固定成员轴。
2. 先确认经纬度展平顺序，再校验图边的端点索引与层级。
3. 用少量格点核对展平顺序、边端点、双向边及自环设置。检查面积损失时用同布局的预测、标签和权重。

# constraints

经纬度顺序、网格层级与边索引随模型图构造复用。

- `merge_meshes` 断言 `np.allclose(mesh_i.vertices, mesh_ip1.vertices[:num_nodes_mesh_i])`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:25`

# next_phase_recommendation

带类型的边在 create_heterograph 指定 labels，普通图读出需要明确节点总数和密集索引。

# fallback

若网格或变量对不齐，先重建变量、通道和时间映射，再验证单步结果。

入口不匹配时，从首个失败形参或字段追到实际实现。`create_graph` 的形参包括 `src`、`dst`、`to_bidirected`、`add_self_loop`、`dtype`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`

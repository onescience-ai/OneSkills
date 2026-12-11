# component_info

GraphCast 的球面网格、图连接、插值或权重与气象张量工具。

实现入口包括 `create_graph`, `create_heterograph`, `add_edge_features`, `merge_meshes`, `get_hierarchy_of_triangular_meshes_for_sphere`。保留原始入口所属模块，以其定义解析本卡列出的分支。

# purpose

先确认经纬度展平顺序，再校验图边的端点索引与层级。

# input_schema

经纬网格和球面三角网格的层级及连接信息。

- `create_graph` 的形参包括 `src`、`dst`、`to_bidirected`、`add_self_loop`、`dtype`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`
- `create_heterograph` 的形参包括 `src`、`dst`、`labels`、`dtype`、`num_nodes_dict`。`src/onescience/modules/utils/graphcast/graph_utils.py:46`
- `add_edge_features` 的形参包括 `graph`、`pos`、`normalize`。`src/onescience/modules/utils/graphcast/graph_utils.py:79`
- `merge_meshes` 的形参包括 `mesh_list`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:25`
- `get_hierarchy_of_triangular_meshes_for_sphere` 的形参包括 `splits`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:47`
- `CellAreaWeightedLossFunction.forward` 的形参包括 `invar`、`outvar`。`src/onescience/modules/utils/graphcast/loss.py:24`
- `CustomCellAreaWeightedLossAutogradFunction.forward` 的形参包括 `ctx`、`invar`、`outvar`、`area`。`src/onescience/modules/utils/graphcast/loss.py:48`
- `CustomCellAreaWeightedLossFunction.forward` 的形参包括 `invar`、`outvar`。`src/onescience/modules/utils/graphcast/loss.py:84`

# output_schema

双向连边、几何特征、插值关系或数据转化结果。

- `create_graph` 的源码返回分支包括 `graph`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`
- `create_heterograph` 的源码返回分支包括 `graph`。`src/onescience/modules/utils/graphcast/graph_utils.py:46`
- `add_edge_features` 的源码返回分支包括 `graph`。`src/onescience/modules/utils/graphcast/graph_utils.py:79`
- `merge_meshes` 的源码返回分支包括 `TriangularMesh(vertices=mesh_list[-1].vertices, faces=np.concatenate([mesh.faces for mesh in mesh_list], axis=0))`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:25`
- `get_hierarchy_of_triangular_meshes_for_sphere` 的源码返回分支包括 `output_meshes`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:47`
- `CellAreaWeightedLossFunction.forward` 的源码返回分支包括 `loss`。`src/onescience/modules/utils/graphcast/loss.py:24`
- `CustomCellAreaWeightedLossAutogradFunction.forward` 的源码返回分支包括 `loss`。`src/onescience/modules/utils/graphcast/loss.py:48`
- `CustomCellAreaWeightedLossFunction.forward` 的源码返回分支包括 `CustomCellAreaWeightedLossAutogradFunction.apply(invar, outvar, self.area)`。`src/onescience/modules/utils/graphcast/loss.py:84`

# parameters

各子模块的构造参数和默认值见使用说明中的代表性签名。

- `StaticData` 的构造或函数参数包括 `static_dataset_path`、`latitudes`、`longitudes`。`src/onescience/modules/utils/graphcast/data_utils.py:11`
- `create_graph` 的构造或函数参数包括 `dtype=torch.int32`、`src`、`dst`、`to_bidirected=True`、`add_self_loop=False`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`
- `create_heterograph` 的构造或函数参数包括 `dtype=torch.int32`、`src`、`dst`、`labels`、`num_nodes_dict=None`。`src/onescience/modules/utils/graphcast/graph_utils.py:46`
- `add_edge_features` 的构造或函数参数包括 `graph`、`normalize=True`、`pos`。`src/onescience/modules/utils/graphcast/graph_utils.py:79`
- `merge_meshes` 的构造或函数参数包括 `mesh_list`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:25`
- `get_hierarchy_of_triangular_meshes_for_sphere` 的构造或函数参数包括 `splits`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:47`
- `CellAreaWeightedLossFunction` 的构造或函数参数包括 `area`。`src/onescience/modules/utils/graphcast/loss.py:11`
- `CustomCellAreaWeightedLossFunction` 的构造或函数参数包括 `area`。`src/onescience/modules/utils/graphcast/loss.py:72`

# key_dependencies

相关源码可见外部导入 `dgl`、`netCDF4`、`numpy`、`scipy`、`torch`。

# usage_and_risks

经纬度顺序、网格层级与边索引随模型图构造复用。

- `merge_meshes` 断言 `np.allclose(mesh_i.vertices, mesh_ip1.vertices[:num_nodes_mesh_i])`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:25`

带类型的边在 create_heterograph 指定 labels，普通图读出需要明确节点总数和密集索引。

# code_references

OneScience 提交 `44d7f1e7876f74b109b195415e9cad75154101fb`。原语 ID 为 `climate.components.graphcast-grid-mesh-components`。

- `src/onescience/modules/utils/graphcast/data_utils.py`
- `src/onescience/modules/utils/graphcast/graph_utils.py`
- `src/onescience/modules/utils/graphcast/icosahedral_mesh.py`
- `src/onescience/modules/utils/graphcast/loss.py`

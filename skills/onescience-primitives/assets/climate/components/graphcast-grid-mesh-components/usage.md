# launch

GraphCast 的数据流同时使用格点、球面网格和连边。先固定经纬展平顺序，构造边后再添加同一坐标基下的几何特征。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.utils.graphcast.graph_utils import create_graph
from onescience.modules.utils.graphcast.graph_utils import create_heterograph
from onescience.modules.utils.graphcast.graph_utils import add_edge_features
from onescience.modules.utils.graphcast.icosahedral_mesh import get_hierarchy_of_triangular_meshes_for_sphere

print("onescience.modules.utils.graphcast.graph_utils.create_graph", inspect.signature(create_graph))
print("onescience.modules.utils.graphcast.graph_utils.create_heterograph", inspect.signature(create_heterograph))
print("onescience.modules.utils.graphcast.graph_utils.add_edge_features", inspect.signature(add_edge_features))
print("onescience.modules.utils.graphcast.icosahedral_mesh.get_hierarchy_of_triangular_meshes_for_sphere", inspect.signature(get_hierarchy_of_triangular_meshes_for_sphere))
PY
```

# input_schema

create_graph 读取 src/dst，异构图还需 labels 和可选节点数；边几何使用位置，球面三角网格由层级与 splits 定义。

# runtime_interfaces

构图函数返回同构或异构图，add_edge_features 为图添加几何特征。网格层级函数返回多级球面网格。

- `modules.utils.graphcast.graph_utils.create_graph` 的调用边界为 `create_graph(src: List, dst: List, to_bidirected: bool=True, add_self_loop: bool=False, dtype: torch.dtype=torch.int32)`。`src/onescience/modules/utils/graphcast/graph_utils.py:10`
- `modules.utils.graphcast.graph_utils.create_heterograph` 的调用边界为 `create_heterograph(src: List, dst: List, labels: str, dtype: torch.dtype=torch.int32, num_nodes_dict: dict=None)`。`src/onescience/modules/utils/graphcast/graph_utils.py:46`
- `modules.utils.graphcast.graph_utils.add_edge_features` 的调用边界为 `add_edge_features(graph: DGLGraph, pos: Tensor, normalize: bool=True)`。`src/onescience/modules/utils/graphcast/graph_utils.py:79`
- `modules.utils.graphcast.icosahedral_mesh.get_hierarchy_of_triangular_meshes_for_sphere` 的调用边界为 `get_hierarchy_of_triangular_meshes_for_sphere(splits: int)`。`src/onescience/modules/utils/graphcast/icosahedral_mesh.py:47`

# main_functions

按经纬展开位置生成边，给边附加几何量；merge_meshes 重用细层 vertices 并合并各级 faces。

# execution_resources

需 DGL、NumPy、SciPy 及所用数据读取库。先用少量网格点检查方向、自环与节点总数。

# operation_limits

merge_meshes 假设粗层顶点是细层顶点的前缀。经纬展开、边方向、面积权重与数据应在相同布局下验证。

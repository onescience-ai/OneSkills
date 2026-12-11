# launch

由 M3Gnet 组织径向、角向及交互层。计算前给定周期原子图与所选 cutoff，交互输出用构图时的边序解释。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.block.mattersim_block import ThreeDInteraction
from onescience.modules.block.mattersim_block import MainBlock
from onescience.modules.embedding.mattersim_embedding import SphericalBasisLayer

print("onescience.modules.block.mattersim_block.ThreeDInteraction", inspect.signature(ThreeDInteraction))
print("onescience.modules.block.mattersim_block.ThreeDInteraction.forward", inspect.signature(ThreeDInteraction.forward))
print("onescience.modules.block.mattersim_block.MainBlock", inspect.signature(MainBlock))
print("onescience.modules.block.mattersim_block.MainBlock.forward", inspect.signature(MainBlock.forward))
print("onescience.modules.embedding.mattersim_embedding.SphericalBasisLayer", inspect.signature(SphericalBasisLayer))
print("onescience.modules.embedding.mattersim_embedding.SphericalBasisLayer.forward", inspect.signature(SphericalBasisLayer.forward))
PY
```

# input_schema

MatterSim 原子图需含匹配的元素、边距离、角向和三体索引。应与 M3Gnet 训练使用的周期边和邻域约定一致。

# runtime_interfaces

ThreeDInteraction、MainBlock 和 SphericalBasisLayer 由上层图模型构造。层返回的节点/边表示按初始化配置交接。

- `modules.block.mattersim_block.ThreeDInteraction` 的调用边界为 `forward(self, edge_attr, three_basis, atom_attr, edge_index, three_body_index, edge_length, num_edges, num_triple_ij, total_num_bonds: int=-1, three_body_edge_map: torch.Tensor=None)`。`src/onescience/modules/block/mattersim_block.py:32`
- `modules.block.mattersim_block.MainBlock` 的调用边界为 `atom_attr`、`edge_attr`、`edge_attr_zero`、`edge_index`、`three_basis`、`three_body_index`、`edge_length`、`num_edges` 等项。`src/onescience/modules/block/mattersim_block.py:188`
- `modules.embedding.mattersim_embedding.SphericalBasisLayer` 的调用边界为 `forward(self, r, theta_val)`。`src/onescience/modules/embedding/mattersim_embedding.py:221`

# main_functions

径向、角向基编码原子邻域，交互块用边和三体特征更新图表示；回归层结合模型缩放。

# execution_resources

需 PyTorch、等变/图环境及配套的缩放统计。三体邻域项可显著增加内存，先选少量原子的周期结构验证。

# operation_limits

更换 cutoff 应重建邻域。解释应力或力之前选定输出级别、相应节点/结构排序和单位。

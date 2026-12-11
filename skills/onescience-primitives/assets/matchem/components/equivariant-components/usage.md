# launch

规则网格群卷积、原子等变收缩和晶体约束使用不同几何表示。实例化前按上层模型核对阶数、坐标基与周期信息。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.equivariant.crystal_symmetry import CrystalSymmetryConstraint
from onescience.modules.equivariant.group_conv import GroupEquivariantConv2d
from onescience.modules.equivariant.mace_symmetric_contraction import SymmetricContraction
from onescience.modules.equivariant.oneequivariant import OneEquivariant

print("onescience.modules.equivariant.crystal_symmetry.CrystalSymmetryConstraint", inspect.signature(CrystalSymmetryConstraint))
print("onescience.modules.equivariant.crystal_symmetry.CrystalSymmetryConstraint.forward", inspect.signature(CrystalSymmetryConstraint.forward))
print("onescience.modules.equivariant.group_conv.GroupEquivariantConv2d", inspect.signature(GroupEquivariantConv2d))
print("onescience.modules.equivariant.group_conv.GroupEquivariantConv2d.forward", inspect.signature(GroupEquivariantConv2d.forward))
print("onescience.modules.equivariant.mace_symmetric_contraction.SymmetricContraction", inspect.signature(SymmetricContraction))
print("onescience.modules.equivariant.mace_symmetric_contraction.SymmetricContraction.forward", inspect.signature(SymmetricContraction.forward))
print("onescience.modules.equivariant.oneequivariant.OneEquivariant", inspect.signature(OneEquivariant))
print("onescience.modules.equivariant.oneequivariant.OneEquivariant.forward", inspect.signature(OneEquivariant.forward))
PY
```

# input_schema

规则网格群卷积输入要有指定群表示，原子张量积使用对应 irreps 和原子邻域，晶体约束依赖晶胞及结构对称信息。

# runtime_interfaces

OneEquivariant 打包选定 style。SymmetricContraction 和群卷积输出等变表示；CrystalSymmetryConstraint 的接口随其结构表示定义。

- `modules.equivariant.crystal_symmetry.CrystalSymmetryConstraint` 的调用边界为 `forward(self, representatives: Tensor, lattice: Tensor)`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `modules.equivariant.group_conv.GroupEquivariantConv2d` 的调用边界为 `forward(self, x)`。`src/onescience/modules/equivariant/group_conv.py:7`
- `modules.equivariant.mace_symmetric_contraction.SymmetricContraction` 的调用边界为 `forward(self, x: torch.Tensor, y: torch.Tensor)`。`src/onescience/modules/equivariant/mace_symmetric_contraction.py:22`
- `modules.equivariant.oneequivariant.OneEquivariant` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/equivariant/oneequivariant.py:17`

# main_functions

群卷积沿离散群作用重排特征，收缩层处理高阶表示，晶体约束按周期结构对称操作更新或验收表示。

# execution_resources

需要 PyTorch 与所选等变库，图或晶体任务另需配套几何。可选 cuEquivariance 后端依赖匹配的硬件和库。

# operation_limits

改变表示阶次、基或宇称后需要重新校对输入和权重。在平移、旋转或晶体对称等价输入上验证适用的输出变换。

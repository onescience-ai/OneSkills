# description

球谐或群等变操作、对称收缩与晶体约束组件。

# when_to_use

选择 `CrystalSymmetryConstraint`, `GroupEquivariantConv2d`, `GroupEquivariantConv3d`, `SymmetricContraction`, `Contraction` 所属实现时，需要按任务数据和预期输出核对下列条件。

先核对阶数和宇称，用变换前后一对相同构型检查等变性。

# inputs

邻域原子特征、表示基及几何约束信息，随组件选择变化。

`CrystalSymmetryConstraint.forward` 的形参包括 `representatives`、`lattice`。`src/onescience/modules/equivariant/crystal_symmetry.py:125`

# outputs

按表示分块的等变特征或满足约束的结构变量。

`CrystalSymmetryConstraint.forward` 的源码返回分支包括 元组 `(self.expand_positions(representatives), self.project_lattice(lattice))`。`src/onescience/modules/equivariant/crystal_symmetry.py:125`

# procedure

1. 固定化学物种映射、图的边索引、周期偏移、截断和目标量的单位。
2. 先核对阶数和宇称，用变换前后一对相同构型检查等变性。
3. 先用同一原子排列检查输出键，再按模型性质比较平移或周期等价构型及物理量。

# constraints

核对表示基、阶数、宇称及周期晶胞约定。

- `CrystalSymmetryConstraint` 构造阶段条件 `site_rotations.ndim != 3 or site_rotations.shape[1:] != (3, 3) or (not site_rotations.shape[0])` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `CrystalSymmetryConstraint` 构造阶段条件 `site_translations.shape != (n_atoms, 3)` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`
- `CrystalSymmetryConstraint` 构造阶段条件 `site_index.shape != (n_atoms,) or site_index.dtype != torch.long` 成立时抛出 `ValueError`。`src/onescience/modules/equivariant/crystal_symmetry.py:9`

# next_phase_recommendation

记录符号、接口约定和检查结果，供消费该组件的模型或数据流使用。

# fallback

若图字段或后端不匹配，先按参考配置构造小体系原子图，再核对周期边和输出单位。

入口不匹配时，从首个失败形参或字段追到实际实现。`CrystalSymmetryConstraint.forward` 的形参包括 `representatives`、`lattice`。`src/onescience/modules/equivariant/crystal_symmetry.py:125`

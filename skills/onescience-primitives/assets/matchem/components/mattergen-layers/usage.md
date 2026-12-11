# launch

由 GemNetT 路径构造图更新层。输入图通常依赖原子类型、周期边、径向与夹角编码，先核对周期图和通道的约定。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.layer.mattergen.atom_update_block import AtomUpdateBlock
from onescience.modules.layer.mattergen.interaction_block import InteractionBlockTripletsOnly
from onescience.modules.layer.mattergen.base_layers import ScaledSiLU

print("onescience.modules.layer.mattergen.atom_update_block.AtomUpdateBlock", inspect.signature(AtomUpdateBlock))
print("onescience.modules.layer.mattergen.atom_update_block.AtomUpdateBlock.forward", inspect.signature(AtomUpdateBlock.forward))
print("onescience.modules.layer.mattergen.interaction_block.InteractionBlockTripletsOnly", inspect.signature(InteractionBlockTripletsOnly))
print("onescience.modules.layer.mattergen.interaction_block.InteractionBlockTripletsOnly.forward", inspect.signature(InteractionBlockTripletsOnly.forward))
print("onescience.modules.layer.mattergen.base_layers.ScaledSiLU", inspect.signature(ScaledSiLU))
print("onescience.modules.layer.mattergen.base_layers.ScaledSiLU.forward", inspect.signature(ScaledSiLU.forward))
PY
```

# input_schema

GemNetT 内部层以周期原子、边、径向基及与三体索引对齐的角向表示为输入。保留对应晶胞和相对位移。

# runtime_interfaces

AtomUpdateBlock 更新原子表示，InteractionBlockTripletsOnly 消费三体关系，ScaledSiLU 由父层配置激活尺度。

- `modules.layer.mattergen.atom_update_block.AtomUpdateBlock` 的调用边界为 `forward(self, h: torch.Tensor, m: torch.Tensor, rbf: torch.Tensor, id_j: torch.Tensor)`。`src/onescience/modules/layer/mattergen/atom_update_block.py:18`
- `modules.layer.mattergen.interaction_block.InteractionBlockTripletsOnly` 的调用边界为 `forward(self, h, m, rbf3, cbf3, id3_ragged_idx, id_swap, id3_ba, id3_ca, rbf_h, idx_s, idx_t)`。`src/onescience/modules/layer/mattergen/interaction_block.py:19`
- `modules.layer.mattergen.base_layers.ScaledSiLU` 的调用边界为 `forward(self, x: torch.Tensor)`。`src/onescience/modules/layer/mattergen/base_layers.py:65`

# main_functions

径向、角向信息根据邻居索引进入交互，原子侧与边侧更新按图方向和周期边组织。

# execution_resources

需要匹配的 PyTorch、图和等变依赖。三体数、邻居截断及隐通道决定资源，先使用小周期晶胞验证构图。

# operation_limits

周期等价输入应对照同一边排序和体系定义。三体映射或 cutoff 变化后要重算相应索引与基。

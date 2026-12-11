# launch

由 MatRIS 图模型提供物种、边索引和三体邻域。可选融合路径需同一构图和精度配置，验证时以基础实现为对照。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.embedding.matris_embedding import AtomTypeEmbedding
from onescience.modules.embedding.matris_embedding import EdgeBasisEmbedding
from onescience.modules.embedding.matris_embedding import ThreebodyEmbedding

print("onescience.modules.embedding.matris_embedding.AtomTypeEmbedding", inspect.signature(AtomTypeEmbedding))
print("onescience.modules.embedding.matris_embedding.AtomTypeEmbedding.forward", inspect.signature(AtomTypeEmbedding.forward))
print("onescience.modules.embedding.matris_embedding.EdgeBasisEmbedding", inspect.signature(EdgeBasisEmbedding))
print("onescience.modules.embedding.matris_embedding.EdgeBasisEmbedding.forward", inspect.signature(EdgeBasisEmbedding.forward))
print("onescience.modules.embedding.matris_embedding.ThreebodyEmbedding", inspect.signature(ThreebodyEmbedding))
print("onescience.modules.embedding.matris_embedding.ThreebodyEmbedding.forward", inspect.signature(ThreebodyEmbedding.forward))
PY
```

# input_schema

元素类型、节点位置及边索引进入图管线。径向基与三体组件使用相同有向边及相应三体索引。

# runtime_interfaces

AtomTypeEmbedding、EdgeBasisEmbedding 和三体嵌入生成相应图表示。融合组件应以基础路径的数据和精度为基准。

- `modules.embedding.matris_embedding.AtomTypeEmbedding` 的调用边界为 `forward(self, atom_type: Tensor)`。`src/onescience/modules/embedding/matris_embedding.py:15`
- `modules.embedding.matris_embedding.EdgeBasisEmbedding` 的调用边界为 `forward(self, graphs)`。`src/onescience/modules/embedding/matris_embedding.py:41`
- `modules.embedding.matris_embedding.ThreebodyEmbedding` 的调用边界为 `forward(self, graphs)`。`src/onescience/modules/embedding/matris_embedding.py:150`

# main_functions

节点根据物种映射编码，边和三体方向经基函数展开，再交给原子图交互或读出。

# execution_resources

需要 PyTorch、对应图和可选融合扩展。运行前检查扩展、目标设备及保存权重的 dtype，先用非融合路径对照。

# operation_limits

边或三体重排后核对对应索引。融合与非融合模式比较需保持结构、权重、单位和数值精度一致。

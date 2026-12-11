# launch

由多尺度网格模型构造 processor，实际调用需要节点和边特征以及降采样层级。先检查粗细节点索引的对应关系。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.processor.oneprocessor import OneProcessor
from onescience.modules.processor.bistride_processor import BistrideGraphMessagePassing

print("onescience.modules.processor.oneprocessor.OneProcessor", inspect.signature(OneProcessor))
print("onescience.modules.processor.oneprocessor.OneProcessor.forward", inspect.signature(OneProcessor.forward))
print("onescience.modules.processor.bistride_processor.BistrideGraphMessagePassing", inspect.signature(BistrideGraphMessagePassing))
print("onescience.modules.processor.bistride_processor.BistrideGraphMessagePassing.forward", inspect.signature(BistrideGraphMessagePassing.forward))
PY
```

# input_schema

多尺度处理器接收节点与边特征、图层级及粗细网格节点映射。传入前检查各级索引范围。

# runtime_interfaces

OneProcessor 选择注册分支。BistrideGraphMessagePassing 返回相应级的更新特征并为恢复阶段保留节点对应关系。

- `modules.processor.oneprocessor.OneProcessor` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/processor/oneprocessor.py:16`
- `modules.processor.bistride_processor.BistrideGraphMessagePassing` 的调用边界为 `forward(self, h, m_ids, m_gs, pos)`。`src/onescience/modules/processor/bistride_processor.py:7`

# main_functions

在逐级图结构上聚合消息，合并粗层表示后依据原映射恢复细层。

# execution_resources

依赖 PyTorch 和配套图运算。内存随各级图和保存的中间特征增长，先用两层小图测试。

# operation_limits

粗细层的节点数量无法确定映射。边或节点重排时同步更新层级与插值索引，再对照相同目标节点。

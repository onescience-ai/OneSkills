# launch

OneFuser 由预报模型的构造器配置。分布式分支从通信环境接收配置，运行前确认压力层、特征顺序、窗口与切分策略。

在已安装 OneScience 及相应依赖的 Python 环境中运行下列命令。输出为所选入口的签名，可用来确认构造参数和调用形参。

```sh
python - <<'PY'
import inspect
from onescience.modules.fuser.onefuser import OneFuser
from onescience.modules.fuser.pangudistributedfuser import PanguDistributedFuser

print("onescience.modules.fuser.onefuser.OneFuser", inspect.signature(OneFuser))
print("onescience.modules.fuser.onefuser.OneFuser.forward", inspect.signature(OneFuser.forward))
print("onescience.modules.fuser.pangudistributedfuser.PanguDistributedFuser", inspect.signature(PanguDistributedFuser))
print("onescience.modules.fuser.pangudistributedfuser.PanguDistributedFuser.forward", inspect.signature(PanguDistributedFuser.forward))
PY
```

# input_schema

气象融合输入应保留变量、压力层、空间 token 和窗口布局。分布式路径需提供模型并行配置和通信环境。

# runtime_interfaces

OneFuser 按注册 style 实例化模块，并透传；PanguDistributedFuser 消费并行配置，返回对应分区的更新表征。

- `modules.fuser.onefuser.OneFuser` 的调用边界为 `forward(self, *args, **kwargs)`。`src/onescience/modules/fuser/onefuser.py:18`
- `modules.fuser.pangudistributedfuser.PanguDistributedFuser` 的调用边界为 `forward(self, x)`。`src/onescience/modules/fuser/pangudistributedfuser.py:8`

# main_functions

按模型窗口组织跨变量交互，分布式层在分片相符时更新局部 token，再交给恢复或下一阶段。

# execution_resources

依赖 PyTorch 和对应通信、注意力后端。按分区核对窗口、隐藏宽度及 all-to-all 或相应通信所需缓冲。

# operation_limits

两个分区张量同形状也可能变量顺序不同。对照小样本单进程、并行结果和分片映射，再验证还原布局。

# launch

```python
from onescience.models.dnabert2 import (
    validate_model_directory, validate_architecture_directory,
)

def check_layout(weights, architecture):
    return validate_model_directory(weights), validate_architecture_directory(architecture)
```

在没有运行时依赖的机器上可用标准库单独检查架构清单，不导入任何模型代码：

```python
from pathlib import Path
from tempfile import TemporaryDirectory

def missing_architecture(folder):
    required = ("config.json", "configuration_bert.py", "bert_layers.py",
                "bert_padding.py", "flash_attn_triton.py")
    return [f for f in required if not (Path(folder) / f).is_file()]

with TemporaryDirectory() as empty:
    assert len(missing_architecture(empty)) == 5
```

# input_schema

示例只检查布局，不执行动态模型代码。传入两个本地目录，留意软链接实际指向与访问权限。

检查报告中区分目录不存在、候选权重为空、分词器资源缺失和架构文件缺失。路径经 expanduser 和 resolve 处理后再对照来源，尤其注意指向不同版本的符号链接。

# runtime_interfaces

`DNABert2Encoder(model_dir, architecture_dir=None, device=None, model_max_length=512)`；`embed(sequences, batch_size=8, pooling='mean')` 要求非空列表和正批量。

模型对象入口与验证器入口的异常时机不同：验证器在读目录时失败，动态类解析在读配置后失败，权重不兼容则在状态装载时暴露。先记录最早失败的阶段。

# main_functions

`load_tokenizer(model_dir, model_max_length=512)` 读取本地词表。`load_sequence_classifier(model_dir, num_labels, architecture_dir=None)` 通过分类映射加载；`load_trained_classifier(model_dir, base_model_dir=None, architecture_dir=None, num_labels=None)` 根据 adapter_config.json 区分适配器与完整权重。

adapter_config.json 的存在会让已训练分类器入口选择适配器分支；dnabert2_training.json 是可选元数据，缺失时内部按空字典处理。不要把普通配置文件当成训练元数据。

# execution_resources

未指定 device 时优先 CUDA，否则 CPU。编码器使用 inference_mode，汇总结果占用主机内存约 4×N×H 字节，另需考虑批次中间张量。

临时隐状态按批内最长 token 数填充；主机还要持有分批数组列表和最终拼接数组。核算主机内存不能只按单个批次计算。

# operation_limits

缺文件先区分架构与权重目录；缺 auto_map 需核对配置来源。适配器必须能解析基座和标签数。目录校验不替代权重完整性与代码安全检查。

若静态清单通过但导入失败，先核对 Python 主次版本与本地二进制扩展版本。若严格加载报告 missing 或 unexpected keys，保留差异列表交给产物提供方，不要静默忽略。

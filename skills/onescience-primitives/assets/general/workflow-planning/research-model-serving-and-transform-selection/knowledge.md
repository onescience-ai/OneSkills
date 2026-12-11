# 推理和离线转换工具的适用边界

当用户实际要求减少驻留内存、离线导出或更换推理后端才使用。先固定原始 checkpoint、输入表示、输出协议、设备/精度和允许误差，再分开测可加载性、逐样本质量与吞吐/延迟。转换不覆盖源；未验证格式、插件和硬件仅作候选。框架声称支持某种 GPU 不证明 DCU 可用；访问远端、云计费和启动服务另需授权。

| 固定来源目录（各行 `SKILL.md`） | 选择与风险 |
| --- | --- |
| `10-optimization/bitsandbytes` | 区分低比特加载、冻结量化底模后做 adapter、以及低比特优化器状态。先做兼容模块、计算 dtype、可训练参数和本地保存/加载测试。 |
| `10-optimization/{awq,gptq,hqq}` | AWQ 和 GPTQ 的校准过程及生成格式不同；记录代表性校准样本、版本、位宽/分组与推理内核。HQQ 的低比特后端逐项验证，不默认可互换。校准数据不应使用确认集。 |
| `10-optimization/gguf` 和 `12-inference-serving/llama-cpp` | 导出时核对架构、词表、特殊 token、聊天模板和模型元数据；加载后检查量化回归。后端和实际 CPU/GPU offload 分别记录。 |
| `12-inference-serving/{sglang,vllm}` | SGLang 和 vLLM 的批量/缓存能力不等于质量提升；核对模板、并发、缓存命中、精度和实际目标设备。默认用本地进程或已有获准端点，不新开公网服务。 |
| `12-inference-serving/tensorrt-llm` | 构建引擎与运行是两阶段；记录 GPU 架构、输入 shape/profile、engine 和运行库身份。没有目标设备加载和逐样本回归，不推荐迁移。 |
| `19-emerging-techniques/{model-merging,model-pruning}` | 合并先验同底模和形状不足以保证输出语义，仍检查词表、头、buffer 和性能；剪枝区分置零、改变结构和实际加速。涉及再训练就交 Trainer。 |
| `19-emerging-techniques/speculative-decoding` | 草稿与目标的 token 空间、采样/接受语义相容；先核对同评测设置的输出等价或规定分布，再报告接受率和端到端性能。 |
| `09-infrastructure/skypilot` | 只作可选站点比较；记录资源申请、抢占、费用、区域与数据出站，不能取代 Runsite/Runtime 或形成默认云后端。 |

本仓库保留[本地转换工具](scripts/local_torch_transform.py)，不注册独立技能，也不自动调度。显式要求离线转换时，可在可信本地项目中调用 `execute(model, run_args, output_dir, tolerance, peer_state=None)`；`model` 必须是 CPU 上的 eval 模型，`output_dir` 指向尚不存在的目录。无 `peer_state` 时对模型子层 `Linear` 做动态 INT8 并导出 TorchScript；提供 `peer_state` 时，调用方先核对底模和特征或词表契约一致，工具再做等比权重合并。工具在写入前重新加载产物并检查给定输入上的误差；这些检查不替代独立评测。回归未通过时不交付转换产物，不改原始权重。

来源：Orchestra Research `773a52944ba4747a18bd4ae9ade53fff041adcbc`（MIT）；本地工具为 OneSkills 自实现。该卡不注册外部量化或服务后端。

# 模型训练工具的选型检查

适用：任务实际具有文本或语义清楚的离散序列，或有待迁移的指定模型。保持科学数据的原生坐标、量纲和分组；语言模型目标不默认用在连续场、能量力或实验计数。Model Design 判断兼容，Compute Planner 比较资源，Trainer 按固定的真实项目版本执行，Runtime 不因知识卡产生新运行通道。

| 固定来源目录（各行 `SKILL.md`） | 选型及验收 |
| --- | --- |
| `01-model-architecture/litgpt` | 原生 LLM 配置、预训练/微调和权重转换入口间不混用；先核对模型名、tokenizer 文件与转换前后 logits。 |
| `01-model-architecture/mamba` | 状态空间模型可作长序列候选；核对选择性扫描内核、同一序列逐步与整段输出、状态跨样本重置。 |
| `01-model-architecture/nanogpt` | 小规模可解释的自回归训练基线；教材入口先验证损失掩码与 train/val 语料，不直接沿用示例的尺度与设备设置。 |
| `01-model-architecture/rwkv` | 循环状态与并行训练有不同接口；固定版本、通道与状态格式，验证整段和逐步读取一致，不以 Mamba 权重替换。 |
| `01-model-architecture/torchtitan` | 预训练拓扑拆为数据分片、张量、流水线和上下文维度，分别记录全局 batch、分布式 checkpoint 及目标拓扑重载；不认为所有组合可用。 |
| `02-tokenization/huggingface-tokenizers` | 固定 normalizer、分词、token ID、特殊符号及后处理；核验原字符 offset 与序列位置、保存加载和 padding/mask。 |
| `02-tokenization/sentencepiece` | 在训练文本拟合 BPE/Unigram，保存归一化、字表与未知字符策略；Unicode 可处理不表示科学符号或分隔不会损失。 |
| `03-fine-tuning/{axolotl,llama-factory,unsloth}` | Axolotl 按 YAML 固定 trainer 和数据映射；LLaMA-Factory 优先检查 dataset registry 和模板；Unsloth 先核验模型/内核支持。三者分别验证样本掩码、可训练参数、adapter 导出与底模版本，不照搬显存宣传数值。 |
| `06-post-training/{grpo-rl-training,trl-fine-tuning,simpo}` | SFT 用输入/目标，偏好优化用同 prompt 配对，在线优化还要记录采样策略和奖励版本。GRPO 记录组采样及组内回报差异、无区分组和生成/更新身份；SimPO 额外核对长度归一化与偏好基线。评估样本不参与奖励调参。 |
| `06-post-training/{openrlhf,verl,miles,slime,torchforge}` | OpenRLHF/verl 要分别绑定 actor、生成、奖励/参考角色及状态；miles/slime 解耦 rollout 与训练时核对策略同步和故障后样本身份；TorchForge 当可组合工具候选，绑定实际扩展点和配置版本。不把 LLM post-training 误路由成有物理环境的科学控制。 |
| `08-distributed-training/ray-train` | 核查 worker 数量与 rank、数据分片、checkpoint/失败恢复，确保未重复读取；是否接入新运行方式由平台另验。 |
| `19-emerging-techniques/{long-context,moe-training}` | 长上下文锁位置编码、最大实际有效长度、截断与分位置评测；MoE 除损失外核查各专家负载、路由/溢出、通信及任务群组退化，不能用路由均匀当科学指标。 |

## TRL 后训练的版本化检查

以下只用于确有文本/离散序列后训练需求、现有入口与依赖相容的任务，不把 GRPO 误路由为科学控制。先固定 TRL、Transformers、PEFT（若使用）、底模、tokenizer 与模板版本。只把目标安装版本实际支持的方法和配置交给 Trainer；实验 API 不直接进入生产运行方案。

| 监督信号 | 候选方法 | 交接检查 |
| --- | --- | --- |
| 语言建模序列，或提示及其示范答案 | SFT | 固定样本形态、模板应用方、截断、packing 和损失掩码。核对格式化后的实际批次：不得重复套模板，选定 assistant/completion-only loss 时目标 token 必须存在并且非空。比较 packing 前后监督边界和有效监督 token 数，不从吞吐推断语义等价。 |
| 同提示下的成对偏好 | DPO 或独立奖励模型 | DPO 更新策略；`RewardTrainer` 学习标量奖励，不交付为策略权重。核对 chosen/rejected 方向、配对边界及参考策略/奖励的身份。 |
| 每个样本有可取/不可取标签，不构成偏好对 | KTO | 确认标签含义、来源、类别比例及独立验证；不凭空拼偏好对来换目标。 |
| 提示与可验证的奖励 | GRPO | 核对奖励方向、版本、每条 completion 的对应关系及组内无区分的处理。按已固定版本核验解析后的 `generation_batch_size` 可被 `num_generations` 整除；若显式生成批次未设，检查该版本据每设备批次、进程数与 `steps_per_generation` 推导出的实际值。Compute Planner 分列生成资源，区分 vLLM 共卡与独立服务。 |
| 提示与已授权教师模型 | 在线教师蒸馏 | 核对目标版本是否支持对应 trainer，绑定教师、学生和输出语义；说明教师访问范围、计算成本与独立对照，不默认上传提示或开启外部教师。 |

用 LoRA 时记录 adapter 目标模块、实际可训练参数、底模版本及重载方式；仅 adapter 不等于完整模型或完整续训状态。优化内核与低精度仅作为候选，需核查目标设备、包版本和等语义对照。没有训练授权时不派发训练、短跑或搜索；单独获准的只读格式检查不得更新参数或提交作业。

来源：选型表为 Orchestra Research `773a52944ba4747a18bd4ae9ade53fff041adcbc`（MIT）；TRL 段为 `huggingface/skills@6d0f08581306e0bf1e5570ba3976de3d39a14c55:skills/trl-training/SKILL.md`（Apache-2.0）。训练授权、失败与独立验证为 OneSkills 适配。不注册第三方 adapter，不复制执行资产；底模、软件依赖和数据许可另验。

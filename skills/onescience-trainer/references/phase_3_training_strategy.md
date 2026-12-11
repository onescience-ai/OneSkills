# 阶段 3：训练策略规划

目标：在完整代码生成或执行前，证明训练目标、优化策略、checkpoint 语义和验证标准是一致的。

## 论文协议与未决项优先

论文复现任务以原始用户要求和上游唯一 `reproduction_spec.md` 为科学协议依据；本阶段的
通用训练建议不能覆盖已核验设定或填补 `UNRESOLVED`。每个 optimizer/lr/epoch、split、
checkpoint 选择绑定目标实验、训练阶段与更新对象；不能把一个阶段的值传播到另一阶段。
缺失时把字段及作用范围交回 paper-repro，按官方 GitHub 补证流程更新同一规格；仍缺失则保留
未决和受影响的构建/运行限制，不用 `ASSUMPTION` 将其变成已采用值。

已授权的 smoke/quick 缩放仅用于明确标注的实验变体，与论文正式配置分开保存。没有 validation
split/选择规则时，不自动设“全部训练”“best val”或“final checkpoint”；禁止训练时只生成
计划/代码，不执行本阶段或后续阶段的训练 smoke、参数更新及作业提交。

## 阶段资源评估

进入本阶段前，必须评估已召回资源是否足以支撑训练策略规划。

- 从已召回资源中筛选能说明 loss、optimizer、scheduler、batch 语义、precision、分布式方式、checkpoint cadence、resume/finetune 行为、日志指标和验证标准的资源。
- 若资源不足以证明训练策略与阶段 1/2 的模型、数据契约一致，应按“训练策略规划”目标再次调用 `type=resource` 技能补充资源。
- 补充召回时应带上已确认的模型身份、数据契约、checkpoint 语义和当前缺口，要求返回可执行训练策略与限制。
- 对检索训练、视觉微调或 TRL 后训练，按实际任务请求对应专业内容及训练内选择与独立评测规则。若批内负例、标注几何或实际监督掩码不符合契约，停止进入训练；选择 best 时必须能把实际指标键与对应落盘 checkpoint 绑定。只做知识、计划或禁止训练时不得派发试跑。
- 不得沿资源 `path` 直接读取资源文件来补洞；只能使用资源技能返回的 `content`、用户明确提供内容或上游已展开内容。
- 在 `training_plan.md` 中记录本阶段使用资源、补召回资源、资源限制、冲突、`MISSING:` 和 `ASSUMPTION:`。

## 训练策略内容

正式训练计划引用已采纳的实验优化训练规格及算力估算。记录有效更新步数、样本数或 epoch、评测与 checkpoint 点位，以及 Runtime 实施的作业上限。模型、输入规模、精度、有效 batch、并行方式或后端变化导致成本依据失效时，将差异交回编排器重新估算。分层缩放和 smoke 产物只在其明确授权的验证范围内使用；只有达到本次正式规格的有效进度并经评测后才进入正式候选。

优先复用原生 trainer。需要新 runner 时比较原生 PyTorch、Lightning 或 Accelerate 与项目约束。按训练协议在 `training_plan.md` 写各项损失的公式、目标量、单位/变换、权重及出处、梯度路径、mask/reduction 和有效元素为空的处理。算子相对 L2 定义分母、范数、聚合和 rollout 时距，原子能量/力明确力与能量梯度约定及原子/结构约简。PDE 残差按需求写坐标导数、初边值及高阶导数精度。

明确设备后端、敏感算子的计算/累积精度、按数据并行副本计算的有效 batch、梯度累积和末批、clip 与 scheduler 的更新步、分布式采样、指标统计量归并及 checkpoint 写入 rank。依据峰值显存和吞吐选择激活重算、DDP、FSDP 或 ZeRO，记录代价、条件和回退。需要 PP/TP 结构改造时，把模型张量和算力拓扑交 orchestrator 路由到 `onescience-parallel`。 [Accelerate](https://huggingface.co/docs/accelerate/en/usage_guides/gradient_accumulation) · [Lightning](https://lightning.ai/docs/pytorch/stable/reference/common/checkpointing_basic)

将 `training_plan.md` 保存到 `trainer_workdir`，并在其中定义训练 runner 契约；该文件是后续 codegen 与 execution 阶段读取的训练计划：

```text
load_config(config_path, overrides) -> config
load_checkpoint(init_or_resume_path, mode) -> weights_or_state
build_dataset(data_manifest, split) -> dataset
build_dataloader(dataset, parameters) -> dataloader
build_model(config, initialization) -> model
build_optimizer(model, config) -> optimizer
build_scheduler(optimizer, config) -> scheduler
train_step(batch, model, optimizer, scheduler, parameters) -> loss_and_metrics
run_training(train_loader, val_loader, state, parameters) -> checkpoints_and_logs
run_evaluation(model_or_checkpoint, eval_loader, parameters) -> metrics_and_reports
```

在 `training_plan.md` 中至少记录：

- 训练目标：从头训练、继续训练或微调
- loss 与 target：主损失、辅助损失、权重、mask、teacher forcing 或 rollout loss
- optimizer、scheduler、warmup、decay、weight decay、EMA
- batch 语义：global batch、micro batch、gradient accumulation、epoch/step 单位
- precision、gradient clipping、seed、determinism 要求
- distributed 方式：single、DDP、FSDP、DeepSpeed、Megatron 或未知
- checkpoint cadence、best model 规则、resume 行为、日志路径和评估 cadence
- 成功标准：至少包括脚本存在性、配置可解析、运行证据、checkpoint 或关键指标要求

专业方案要求联合开发选模时，落实固定对照、允许的配置差异、开发指标和筛选顺序。先使用协议规定的适用条件筛选候选 checkpoint，再按已采纳的排序及并列规则选择。若协议使用单一过程指标并在下游复评，则分别保留这两阶段的身份。无合格 checkpoint 时回传实际结果与已保存权重，交由编排续接专业判断。

## Resume / Finetune 语义

`train_from_scratch` 使用约定初始化，`init_from_checkpoint` 或 `finetune` 导入权重并设置新训练状态，`resume_training` 恢复所承诺的状态。核对 checkpoint 模型、optimizer、scheduler、global step、精度 scaler/EMA（适用时）、数据 sampler 和 RNG（有等价续训要求时），检查后端、world size 和分片兼容。若不兼容，按原契约选择受支持的重分片或提出权重初始化方案，训练语义变化交编排决定。

必须明确：

- `resume_training` 是否恢复 optimizer、scheduler、global step、scaler、EMA 和随机状态
- `finetune` 是否替换 head、冻结模块、调整学习率、重置 optimizer/scheduler
- `init_from_checkpoint` 是否仅加载模型权重而不恢复训练状态

如果 checkpoint 与用户目标不匹配，记录冲突并返回 `partial` 或 `blocked`，不要默认为 resume。

## Smoke 规划

完整执行前，优先做低成本 smoke 规划：

- 配置能否被解析
- checkpoint 路径能否定位
- 训练入口是否存在或足以生成
- 训练数据是否能对应最小 batch 契约
- 预期日志、checkpoint 和 metrics 输出位置是否清晰

如果缺失 package、环境或加速后端，把来源和触发证据记录下来，并在阶段 5 的 `runtime_request.json.package_requirements` 中交给 `onescience-runtime`；如果因缺少配置、checkpoint 或数据契约失败，返回阻塞状态。

## 按任务规格确定训练规模

以已核验的发布配置、论文或可比运行记录确定参照。训练计划列出数据覆盖、模型容量、有效 batch、更新量、调度、验证频率和 checkpoint 选择。按已采纳的专业规格实施增减，记录原参照、变更依据、检验目标和固定项。目标设备承载不足时，交编排器组织显存和吞吐测量，并评估等有效 batch 的梯度累积、并行或保留训练状态的分段续训。

上游采纳分层验证时，按 `tier_config` 中该阶段的规格设置训练量、预算和验证范围。

| 阶段 | 用途 |
|---|---|
| `tier_0_smoke` | 核验入口和数据流，按授权执行最小检查。 |
| `tier_1_quick_repro` | 执行已采纳的小规模验证或初筛，登记可支持的结论。 |
| `tier_2_full_repro` | 完成当前正式训练规格并交付相应的模型与评测。 |

### Early Stopping

按已采纳的协议实施早停。阈值、预热、观察频率、耐心和最低训练进度由专业方案依据开发观测和目标指标确定。记录实际触发条件、更新量和对应 checkpoint。

### Tier 结果回传

训练验证完成后（阶段 6），在 `execution_result` 中追加 `tier_result` 字段：

```yaml
tier_result:
  tier_id: "tier_1_quick_repro"
  status: "pass"
  checks_passed: 4
  checks_total: 4
  completed_epochs: 30
  stopped_early: false
  best_val_loss: 0.042
  model_weights_paths:
    MLP: "metrics/10_samples/MLP/model.pt"
    PointNet: "metrics/10_samples/PointNet/model.pt"
  test_rmse:
    MLP: 0.589
    PointNet: 0.757
```

根据本层的实际检查填写 `tier_result`。编排器更新该层的证据，并核对父任务的正式训练和评测待办。

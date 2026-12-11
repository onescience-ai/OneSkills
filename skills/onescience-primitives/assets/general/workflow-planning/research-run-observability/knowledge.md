# 科研记录、跟踪与报告

无观测需求时沿用现有 Trainer 和 Runtime。分析消费获准项目记录，先拿参数、指标口径、失败状态、尝试 ID、代码/配置/数据散列和实际输出，不依赖托管页面继续存在。用户科研数据、原始对话和日志不能因为跟踪工具可用而自动上报。

有界短训关联 `task_id → trial_id → attempt → Runtime job identity`，保留实际生效配置、有效训练时间、独立计量的作业墙钟及原始日志。`karpathy/autoresearch@228791f` 的 `results.tsv` 体现逐试验记录；OneSkills 把技术失败、有效负结果和未执行分开，不补零。跨会话优先按同一原作业观察；已终态可复用，尚未提交按原身份恢复，重试只按 `experiment_ledger_contract` 新建尝试。

| 固定来源目录（各行 `SKILL.md`） | 本地决策 |
| --- | --- |
| `13-mlops/mlflow` | 区分 experiment、run、参数、带 step 的指标和 artifact；读取本地获准 tracking store。跨跑比较前先验证数据和指标一致；Registry 版本不是训练数据版本。 |
| `13-mlops/swanlab` | 对接本地/自托管记录前绑定项目、实验、指标和版本，检查缺步和重启。远端 sync 和资源写入需另有授权。 |
| `13-mlops/weights-and-biases` | mode、run ID 和 artifact 版本/别名分开；优先读取离线或已授权的结果，扫描默认上传能力，不让 sweep 按自己预算继续试验。 |
| `13-mlops/tensorboard` | 事件重启时保留 attempt、墙钟和真实 update step，去重先验恢复身份；单条曲线不证明科学复现。 |
| `17-observability/phoenix` | 跟踪跨步骤调用采用 trace/span 与本地业务 ID 关联；仅保存必要结构和脱敏摘要。独立 benchmark 的数据和版本不从 trace 猜。 |
| `14-agents/a-evolve` | 用冻结离线基准比较 prompt/skill 变体，给定允许的编辑范围、验证和人工晋升；不得用用户任务自动修改生产技能。 |
| `20-ml-paper-writing/{presenting-conference-talks,systems-paper-writing}` | 汇报区分研究问题、反证和局限；系统效率报告按用户可用指标固定硬件、数据、冷/热启动与测量预算，并保留逐级归因和对负结果的限制。会议格式另核。 |

## Trackio 的可选回读

只在明确要求且目标已有获准的 Trackio 数据或读取接口时使用。绑定项目、分组、`run_id`、配置与数据指纹、指标名、全局更新步和尝试 ID；重启导致回退或缺步时保留原观测，不拼成单调曲线。告警仅作为诊断线索，按同一 run 的步或时间查询附近指标，再与 Runtime 回执或日志核对；不能代替终态、预算结算、独立评测，也不直接触发调参或重训。

沿用当前监控默认后端。不因知识召回创建 Space、同步数据或发 webhook；远端写入和可见性另行授权。缺读取接口时报告未验证，不能用本地合成曲线填补。

来源：原工具表为 Orchestra Research `773a52944ba4747a18bd4ae9ade53fff041adcbc`（MIT）；Trackio 段为 `huggingface/skills@6d0f08581306e0bf1e5570ba3976de3d39a14c55:skills/huggingface-trackio/`（Apache-2.0）的 `SKILL.md` 及告警、回读参考。未引入外部追踪服务或执行资产。

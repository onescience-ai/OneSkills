# 模型训练交接

专业方法从资源取得，当前方案由对应专家返回。已有论文规格、原生训练协议和用户限制优先；缺失事实留待核验。

1. 记录训练模式、模型/入口版本、数据与权重来源及停止条件。以 `training_contract` 引用已核验的参照配置、数据清单、训练计划、checkpoint 和专业验证协议。正式规格明确数据覆盖、模型容量、有效 batch、更新量、调度和选点规则。短试验在计划中记录具体用途及结论范围。已有入口满足要求时用 `entry_kind=direct_reuse`。
2. 按实际入口、输入规模、精度、更新参数和并行拓扑调用 Compute Planner，取得 `resource_requirements`。入口或规模变化后重算。
3. Trainer 提供入口所需资源及校验条件。编排器把本轮已召回的 README、资源卡或知识摘要交给 resource-fetch，按其名称提取规则填入现有 `intent=provision` 请求。开始目标站点上的准备前，派发 Runsite 与 Installer，传入任务目录、`resource_requirements`、`job_resources` 和站点约束。核验任务配置和两份回执后登记任务绑定。已有适用绑定时直接复用。 [取件名称提取](../../onescience-resource-fetch/SKILL.md#执行流程) · [执行站点与环境交接](execution_handoff_contract.md#执行站点与环境交接)
4. 编排器将已绑定的站点、环境和资源需求交给 Runtime，在目标环境运行 `prepare_training_resources.py`。随资源请求传入 `artifact_layout`。取件先查绑定的共享根，缺项按任务内的资源角色目录发布。将成功回执的 `remote_input_manifest` 合并到训练输入清单，再完成入口预检和正式训练。换站后重新核验资源在新目标上可用。 [训练任务资源准备](../../onescience-resource-fetch/references/provision_contract.md#训练任务资源准备)
5. Trainer 保存当前训练规格和所需运行产物，由编排器正式派发 Runtime 消费下列输入，再以真实回执续接 Trainer 验收；不由 Trainer 自行调用，也不重复提交。运行回执沿用账本所绑定的业务步骤/尝试及作业身份，编排另记录依赖派发关系，不改准入身份。Slurm 参数由 Runtime 合并并渲染，Runsite 不召回算力专家或生成脚本。

| `step_handoff.inputs` | 内容 |
|---|---|
| `training_contract` | 模式、入口路线和专业契约/计划的路径及指纹 |
| `resource_requirements` | 节点/卡/CPU/主机内存/时长估算及每卡显存、依据与适用入口 |
| `job_resources`、`user_limits` | 明确作业参数与预算上限；不冒充站点默认值 |
| `site_policy`、`target_identity`、`site_facts`、`config_path` | 已授权策略、Runsite 正式回执中的目标、站点事实与任务配置绝对路径 |
| `remote_input_manifest` | 代码、真实数据、权重/状态、变换的来源与目标路径、版本/散列及共享/上传/下载方式 |
| `job_control`、`resume_manifest_path` | 原步骤/尝试身份、原生运行 ID 和恢复入口 |

远端输入必须在目标环境验证可读及身份一致；预检只安装该入口的依赖。Runtime 持续观察同一运行的状态、日志和产物；队列等待或连接中断不等于训练失败。在途回执按作业生命周期续接，不重复提交。宿主不支持主动唤醒时说明恢复入口，不承诺无人值守后台监控。

失败按证据路由：代码由 Coder 修复，环境由 Installer 处理，容量/拓扑交 Compute Planner 和 Runsite，科学协议问题回对应专家。保留原契约、数据指纹和完整 checkpoint 语义，在原授权与预算内继续；重试耗尽或没有有效修复时返回具体阻塞。Trainer 按同次运行的真实更新、停止原因、权重和专业指标验收，短运行只报告实际验证范围。

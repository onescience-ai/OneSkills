# 作业生命周期

新提交继续使用 runsite、installer 和既有通道模板。Runtime 默认保存 `.onescience/runtime/<task_id>/<step_id>/<attempt>/job.json`。已登记 `active_step.round_index` 的新步骤保存在对应 `round_<次数>/runtime/` 下，工具使用同一步骤的已落盘路径恢复与重试。默认将本次提交、执行日志和就地可验收的中间产物放在该尝试工作目录，任务指定的运行目录通过 `local_work_dir` 或目标站点路径传入。工具返回实际引用，调用方沿用该引用。含路径分隔符等特殊字符的标识由工具映射为安全目录名。运行记录不包含凭据。 [任务约束与产物目录](../../onescience-orchestrator/references/task_output_layout.md)

## 确认数据首次访问

各通道执行当前动作前，若该动作将首次读取科研闭环协议绑定的确认数据，核对当前轮次、冻结身份、确认 manifest 以及编排器绑定的 `record_access` 正式回执。缺少匹配回执时将访问依赖交编排器，收到回执后续接原步骤。查询已有作业状态不触发新的数据访问登记。

## 启动和观察

在工作区以业务步骤的身份调用 `python <runtime>/scripts/job_lifecycle.py <action> --workspace <project> --task-id <task> --step-id <step> --attempt <n>`。`submit_and_wait` 和 `submit_only` 另用 `--input <submission.json>`。按下面字段从正式 handoff 和当前 preflight 组装输入。

```json
{
  "channel": "local_slurm",
  "owner": "onescience-trainer",
  "local_work_dir": "work/train-fno",
  "target": {"script": "run_job.slurm"},
  "preflight_receipt": {"path": "work/train-fno/installer-preflight.json", "sha256": "<回执文件 SHA-256>"},
  "resource_resolution_path": "work/train-fno/job_resources.json",
  "resume_manifest_path": "work/train-fno/trainer_run_manifest.json",
  "required_artifacts": ["checkpoint.pt", "metrics.json"],
  "budget": {}
}
```

提交输入有 `preflight_receipt` 时，Runtime 从任务内经过哈希核验的 Installer 回执判定就绪，并校验当前站点、环境和设备绑定。已有调用的三个预检状态字段仍可提供，且要与回执一致。渲染时使用同一份预检回执和 `resource_resolution_path`，新版启动回执记录两者的哈希。

本地 `local_work_dir` 支持项目相对路径和独立的绝对目录。脚本和待回收产物按实际工作目录解析。SSH `target` 增加已确认的 `host` 和 `work_dir`，后者为已展开的远端绝对目录。远端先按原流程上传模板。确保每个业务尝试的运行目录和输出可区分，路径已有旧产物时工具会检查是否出现新文件或变更。`required_artifacts` 使用工作目录相对路径。`budget` 保存原预算和已用资源证据，由编排和业务 owner 核实。使用作业资源解析时传 `resource_resolution_path`，引用项目内解析结果；有延后容量检查时，提交工具验证渲染脚本中的前置守卫及其 sidecar，散列纳入同次尝试指纹。重启提交使用新 attempt，抢占续训把已验证的 `parent_checkpoint` 随新输入交接。

科研闭环的新试验传原准入回执、`budget.campaign: {trial_id, max_cost, budget_unit}` 与配置指纹。`job_lifecycle.py` 提交时调用 `experiment_admission.py` 核验原预留、授权和身份，预算账本由 `experiment_ledger.py` 持久化。Slurm 的 `wall-seconds` 采用调度时限与目标端 `timeout`，按整分钟取预算和模板的较小值，终态取 `sacct ElapsedRaw`。本地直跑使用独立进程组与 GNU `timeout`，受管进程写入实际墙钟秒数。训练命令须在受管进程组内运行。耗用缺失保持未知，结算走 Runtime 账本模式。续接用原身份。

- `submit_and_wait` 提交后观察一段有限窗口，`submit_only` 提交后立即返回当前回执。用 `wait --wait-seconds <seconds>` 继续等待，直到同一任务达到终态、业务预算触发或用户指定只提交。单个工具观察窗到期时保持在途。
- `observe` 只按原目标和原身份查询。Slurm 先查 `squeue`，再查 `sacct` 的主作业记录。证据缺失时使用同一包装脚本的原子退出回执。直跑从 Linux 进程组身份和退出凭据中核实状态。查询暂无证据时保持 `unknown`。
- `cancel` 只对已核实身份的作业发起原通道取消，后续观察实际终态。进程组取消核对 PID、启动标识和 boot ID。终态不会因随后收到活动状态而倒退。
- 提交前先保留关联标记并持久化 `submitting`。回执丢失时同 attempt 查询原关联标记，重放提交命令只会返回已有记录。无明确拒绝证据时不启用新 attempt。需要跨节点恢复时保留旧 ID、预算及已确认的业务 checkpoint。
- SSH 通过 rsync 增量回收，使用提交时的端口和密钥引用。新作业收集 `logs/<marker>/` 和指定产物，历史作业按已登记的路径回收。`logs` 记录当前本地副本的文件身份与偏移，截断及替换后以新副本为准。日志状态与 required artifacts 的回收状态分别记录。作业成功但产物未回收时保持在途，下一次查询继续收集。没有新日志时按调度状态、进程或已约定的业务心跳判断。

## SCnet 接口

以单次调用的环境变量 `ONESCIENCE_CONFIG_PATH` 指向本任务 Runsite 配置。使用 scnet-chat 且绑定了 `scnet_env` 时，设置 `ONESCIENCE_SCNET_ENV` 为该文件的绝对路径。查询和回收采用原作业回执的引用。

`target` 使用已解析的 `work_dir`、`provider`、`region` 及实际 `queue`。`provider` 为 `mcp` 或 `scnet-chat`。`target.cluster` 若提供表示 Slurm 集群名；平台集群 ID 属于资源 `target_identity`，二者不能混用。持久化工具先预留，只有当前调用返回 `backend_action_permitted=true` 时，runtime 才通过原 provider 发起一次提交，并使用返回的唯一 `job_name`。收到结果后调用 `record --input <receipt.json>`，提供原 `target`、`marker`、`source`（provider）、平台 API 的 `identity.platform_task_id` 或 MCP 原生 sbatch 的 `identity.job_id`（数字字符串；可附 `cluster`），两种真实 ID 同时已知时 MCP 可一并记录；没有平台 ID 不伪造。身份在首次绑定后保持不变。另提供归一化的 `execution_state` 和真实 `exit_code`。provider 的明确终态语义或实际退出凭据用于确认成功，不能根据提交回执推断。

后续查询和产物下载沿原 provider 和区域执行；平台身份使用平台查询，原生 Slurm 身份通过同一 MCP 远端命令执行 squeue/sacct/scancel，再用 `record` 更新实际证据，不因持有 Slurm ID 改用提交机查询。提交结果不明时，按唯一名称查询同一区域，只有唯一匹配才绑定旧 ID。SCnet 取消使用 `cancel` 预留一次请求，通过原 provider 取消已绑定 ID，再查询真实终态。日志和产物下载到工具输入的本地工作目录后再记录观察。已确认回收的文件在回执的 `synced_artifacts` 中传工作目录相对路径。

## 续接流程

新作业将 `local_log_dir` 与执行目录分别持久化。未指定时从任务布局的 `logs` 派生，默认在任务根的 `logs/` 下按轮次、任务、步骤、尝试分目录。直跑和 Slurm 在本地直接使用该目录，SSH 从远端执行目录收集到同一绑定，平台作业按该位置下载。状态记录和运行回执引用实际日志。旧作业兼容原日志路径。

1. runtime 的 `partial` 加 `observation.in_flight_job` 为可恢复回执。业务 owner 保存当前 manifest、handoff 和运行记录引用，编排将该引用写入活动步骤。
2. 新会话运行 `python <orchestrator>/scripts/resume_runtime_job.py --workspace <project> --task-id <task>`。工具按当前任务、step 和 attempt 解析本地记录，检查引用和 owner。`observe` 表示继续原作业查询及回收，`resume_owner` 表示把返回的 `execution_result`、产物引用和原 manifest 交回业务 owner。收到宿主唤醒提示时可加 `--event <event.json>`，提示必须含同一任务、步骤、尝试、运行记录路径和外部身份。提示本身不改变作业状态。
3. host 为同一工作区串行派发恢复。编排收到提示后重新观察并核对当前步骤、用户范围和剩余预算。已关闭或旧 attempt 的信号被忽略。trainer/infer 从中断阶段继续验收，runtime 独立步骤直接返回运行事实。编排只按该尝试的正式结果启动下游。

本仓库提供运行持久化、主动恢复和宿主提示校验。会话退出后的自动唤醒由宿主提供持久轮询或回调、工作区串行调度和任务恢复入口。

## 跨轮与非训练成本绑定

后继轮次沿[多轮契约](research_rounds.md)办理，旧作业、回执与冻结协议不改写。新轮原Task State投影未更新、预留属于已关闭轮次或确认样本曝光冲突时不得新提交。已有作业仍按原身份观察和结算，不能因新轮重复提交。

获准的infer/runtime预检诊断可使用同一campaign预算预留，owner与回执绑定；缺省Trainer保持旧行为。整体execution_allowed=false禁止新执行，禁止训练不能通过改owner绕过。所有真实运行仍须preflight及对应业务manifest，不因账本登记而自动执行。

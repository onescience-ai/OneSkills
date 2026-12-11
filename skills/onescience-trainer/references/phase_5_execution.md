# 阶段 5：训练执行

目标：Trainer 整理训练执行需求及验证，Runtime 提供运行事实。包、硬件、环境及运行需求由编排器按正式 handoff 派发，不由 Trainer 自行调用 Runtime 或环境技能。

## Runtime 交接

训练的算力与调度要求随 `runtime_request.json` 交接。编排器按[执行站点与环境交接](../../onescience-orchestrator/references/execution_handoff_contract.md#执行站点与环境交接)完成 Runsite 选站和 Overlay Base 选择，并使用通过验证的回执准备目标环境。

启动 runtime 前保存 `trainer_run_manifest.json`、runtime 请求和当前阶段。在途回执保持当前尝试及 `resume_manifest_path`。恢复时读取同一 manifest，继续原运行的回收或训练验证。抢占后由 trainer 核对 checkpoint 兼容及剩余预算，交给编排决定新尝试。

准备 `trainer_workdir` 下的 `runtime_request.json`，在正式结果的缺项/建议中交编排器派发 Runtime；保存阶段、输入引用和恢复位置。编排器取得运行回执后续接 Trainer，再将真实结果写入 manifest 并完成训练验收，不重复提交：

```json
{
  "task": "run training",
  "code_save_dir": "",
  "trainer_workdir": "",
  "workdir": "",
  "entrypoint": "",
  "command": "",
  "execution_mode": "local | local_slurm | remote_slurm | remote_direct | unknown",
  "hardware": "",
  "resource_requirements": {},
  "package_requirements": [],
  "environment_requirements": {
    "python": "",
    "frameworks": [],
    "accelerator": "",
    "memory": "",
    "modules": [],
    "conda": "",
    "container_or_image": ""
  },
  "knowledge_inputs": {
    "source_capture_path": "",
    "training_knowledge_path": "",
    "data_manifest_path": "",
    "training_plan_path": ""
  },
  "preflight_checks": [],
  "expected_outputs": [],
  "init_checkpoint": "",
  "resume_checkpoint": "",
  "train_command": "",
  "expected_checkpoints": [],
  "expected_metrics": [],
  "log_dir": "",
  "manifest_path": "",
  "job_control": {"action": "submit_and_wait"}
}
```

`job_control` 可省略，默认等待同一次提交。向 runtime 交接时映射到 `step_handoff.inputs.job_control`，将 `manifest_path` 用作 `resume_manifest_path`。沿用原业务 `task_id`、`step_id`、`attempt` 和训练授权。原请求与在途回执保留在同一工作目录。

若编排提供 `inputs.resource_requirements`，核对其拓扑与实际训练入口一致，随 `runtime_request.json` 原样传为 runtime 的 `inputs.resource_requirements`。冲突交回编排，不为适配估算擅改训练参数。

科研闭环的提交须收到账本的 `inputs.campaign_admission`、`inputs.campaign_budget` 和 `inputs.configuration_fingerprint`，沿用原任务、步骤和 attempt。在 Runtime 提交 JSON 中分别设为 `campaign_admission`、`budget.campaign`、`configuration_fingerprint`。站点无法施加强制时限时回报未执行。普通训练沿原执行契约。 [训练试验的准备、提交和验证](short_trial.md)

`package_requirements` 和 `environment_requirements` 来自 `step_handoff.inputs.runtime`、`trainer_workdir` 中保存的 `training_knowledge.md` / `training_plan.md`、项目 `requirements.txt` / `pyproject.toml` / 环境文件、官方 README、导入错误或训练计划。只记录有来源的信息；无法确认版本时写入范围、约束或 `MISSING:`，不要猜测精确版本。只交接当前入口的依赖，旧版框架与 CUDA/DCU 扩展按兼容范围隔离。

无论本地或远程执行，都将 package 和环境需求记录到请求；由编排器派发运行依赖，保留用户明确的 SLURM、SCnet、SSH 或本地意图。

`training_contract`、`job_resources`、`user_limits`、`site_policy`、`target_identity`、`site_facts` 和 `remote_input_manifest` 随同一请求转入 runtime 的 `inputs`。尚未确定的站点交回 Runsite；本地资源足够须有有效可见设备及可用容量证据，不能只凭机器装有 GPU/DCU。远端逐项核对数据、权重、变换和代码的可见路径，不能把上传训练脚本视为完成输入准备。

## 执行前检查

确认：

- `trainer_workdir` 中所需知识文件已存在，并已据此构造 `runtime_request.json.knowledge_inputs`
- 入口文件存在
- Config、checkpoint 和输入文件存在或可解析
- 输出目录可写
- 数据 manifest 满足训练输入契约
- 需要安装或确认的 package 已写入 `runtime_request.json.package_requirements`
- Python、框架、加速后端、内存、模块、conda、容器或镜像需求已写入 `runtime_request.json.environment_requirements`
- 对大型下载、package 安装、环境修改或远程提交等需要授权的操作，已获得用户授权；未授权时返回 `blocked` 或把执行标记为 `pending`

执行前检查、命令构造和失败诊断应以 `trainer_workdir` 中保存的知识产物为准，不要在这些文件已存在时重新凭会话上下文猜测训练入口、checkpoint 语义、数据格式、恢复策略或预期输出。

## 证据捕获

关联运行 ID、配置和数据指纹、训练模式、恢复来源、实际设备/精度/拓扑、日志、checkpoint 或分片索引及指标。通过 runtime 获取执行事实，trainer 检查产物语义。

将以下内容捕获到 `runtime_result.json`：

- 命令或提交脚本
- 执行通道和目标
- runtime 处理 package / 环境需求的结果
- Job ID 或进程退出码
- 日志路径和已同步日志路径
- 输出文件、checkpoint 和关键指标
- 可用时的运行时长
- 失败时的失败分类

执行后更新 `trainer_run_manifest.json`。如果执行失败且没有产生可检查输出，不要继续进入验证；将失败证据写入 `execution_result.observation.risks` 和 `missing`，供 orchestrator 更新 Task State。

`runtime_result.json` 中引用的日志、输出文件、checkpoint 和 metrics，必须来自同一条真实执行命令或提交记录。若执行在产出结果前失败或被阻断，`runtime_result.json` 只能记录阻断 / 失败原因、命令或提交状态、已有日志（若有）以及缺失的 expected outputs；不得为了满足 `expected_outputs` 回填模拟 metrics、predictions、targets 或合成日志片段。

作业仍在途时沿用原运行 ID 继续查询，不提交第二份。代码失败返回真实 traceback、配置和失败位置，由编排安排 Coder 修复；环境问题归 Installer，容量/拓扑问题交回算力规划与 Runsite。修复后复用原契约和已验证输入，在原授权及预算内建立新尝试；科学协议需变更时先回编排。训练停止条件未满足不能宣告完成，重试耗尽或同因重复且无新修复时返回具体阻塞。

## 可选训练监控

仅用户请求或继承的 handoff 明确要求监控时使用。

显式跟踪时沿用运行身份与事件接口，在训练契约注明真实更新步、阶段、指标名和聚合方法。运行后按 [实验跟踪记录](workflow_contract.md#实验跟踪记录) 将事件源、配置/数据指纹和最佳 checkpoint 关联到现有 manifest。后端就绪、训练日志和业务终态各自记录。

通过 resource 取得 pytorch-training-monitoring-integration、onescience-training-monitoring 和 native-tensorboard-monitoring 的真实正文；OneCode 另取 onecode-training-monitoring。任务卡统一维护正常流程和后端策略，各工具卡提供接口与示例。正常生成、提交和训练不额外执行 verify，也不要求召回监控验收契约；仅用户明确要求验证或诊断时读取 training-monitoring-verification。

正常流程：生成训练代码 → 初始化时选择后端 → 训练写事件并在结束时刷新、关闭 → OneCode 按现有流程采集展示。训练结果以真实进程/调度结果为准，不增加监控验收门槛。

OneScience 监控接口兼容且初始化成功时优先使用；缺包、接口/依赖不兼容或初始化失败时使用原生 TensorBoard。两者均不可用时告警并继续已获准的训练。后端在初始化时确定，训练中不反复切换；显式关闭监控时不初始化任一后端。监控异常不改变训练退出码、不触发重训，真实训练异常正常传播。

两个后端复用现有任务身份、独立事件目录及采集交接，OneCode 继续按已绑定目录采集标准 TensorBoard 事件。不新增上报机制、任务类型或采集服务。只生成代码时不启动训练，不登记实际运行。

保留实际训练入口和原有运行回执，记录事件目录与监控告警即可。正常训练不提交独立 verify 作业、不附加事件点数或页面验收；用户明确要求排查时再检查当前运行，不为监控问题重训。

## 当前轮次与整体授权

多轮输入保留当前round_id及原参照，campaign_admission须对应活动轮；新轮按Runtime open_round回执由编排器更新Task State后续接，不重置父预算。真实数据访问manifest在适用record_access中登记，独立性仍沿数据/评测契约。execution_allowed=false禁止任何新执行，training_allowed=false禁止训练；训练完成只返回本trial证据，不自行追加下一轮。

# OneCode 训练监控平台接入契约

本卡只描述 OneCode 平台协议，不是 OneScience API。通用指标调用分别召回 tools/onescience-training-monitoring 与 tools/native-tensorboard-monitoring。运行清单 onecode.training/v1 与数据库记录 schemaVersion=4 是不同协议，不可混改。

来源版本与核对文件见 source.json；生成和执行无需访问平台或 OneScience 源码。保留现有工具实际可用性，不虚构工具动作。

## 项目配置、执行与身份


### 训练优先与本次执行声明

训练是否成功以真实进程退出或调度器结果为准；监控是尽力接入的附加能力。监控后端按任务卡优先 OneScience、不可用时使用原生 TensorBoard。两者均不可用，或配置、连接、写入、上报、关闭失败时记录监控告警，不阻止训练、不改变训练退出码，也不自动重新提交。模型、数据、forward/backward、优化器与 checkpoint 的真实异常仍正常失败，禁止把训练循环放进监控异常捕获中。两个后端共用已有身份、目录绑定和采集流程；初始化完成后不切换，不同时写两套指标。

生成监控代码时交付训练脚本、业务配置与已有监控适配。不在项目文件中登记训练入口、包装脚本或完整命令，也不增加一份训练入口目录。只生成代码时不登记运行、不启动训练。普通安装、下载、预处理、检查和 verify 不开启训练监控。

监控需求来自本次用户请求或明确继承的 handoff。实际执行由原提交工具携带 onecode_execution={task_type:"training",monitoring:{enabled:true}}。平台分配 task/run/attempt，保存执行关联和采集进度；用户无需手填平台身份、连接或事件目录。

### 现有执行入口与当前运行身份

沿用现有 shell、SSH、SCNet 工具和权限机制；不创建另一套执行入口。监控元数据随本次提交传递，不先调用 training_monitor 登记脚本。MCP 在 monitoring.work_dir 中传本次实际绝对远端工作目录；平台复用实际提交的 MCP 连接和 region，通过现有文件工具采集。SSH/本地复用实际执行连接及其授权目录，不能把项目默认工作目录当作授权根。代码生成与执行可同轮、跨轮或跨会话，保持“暂不运行”等原始限制。

区分命令发起位置、实际训练环境、采集连接：OneCode 本地 Bash 里的 SSH 命令在远端训练，不能把本地当成采集目标。平台只对可确认的执行形态自动准备监控：原本地/SSH执行、单条 literal SSH 远端命令及原 SCNet 提交。连接通过账号已有目标的主机、用户、端口唯一匹配，仍校验访问范围；不能把 DCU、队列或 region 当成文件连接，也不能取消目标校验。不可识别的嵌套包装、动态展开、多跳或不确定目标保留原训练命令，监控报告 unavailable，不扫描任意脚本源码猜执行链。

监控准备成功时，平台为当前调用分配 task/run/attempt 身份、独立 ONECODE_TENSORBOARD_DIR，并直接将该目录绑定为采集来源，同时持久化当前 session。在现有传输边界注入 ONECODE_TASK_ID、ONECODE_RUN_ID、ONECODE_ATTEMPT_ID、ONECODE_EXECUTION_TARGET、ONECODE_TENSORBOARD_DIR、ONECODE_REGION 等上下文；ONECODE_RUNTIME_MANIFEST 路径继续保留兼容和特殊报告用途，默认目录采集不要求写入该文件。本地/SSH 默认不轮询报告，SCNet 可独立读取报告确认实际子作业。支持的直接 SSH 形态把变量注入远端命令。调度脚本需保持已有环境继承（例如 sbatch 默认/--export=ALL），不可自行丢弃或重写这些变量。对自定义包装脚本不声称自动跨越隐藏传输边界；监控不可用不影响原训练。

监控准备失败时返回 ONECODE_EXECUTION_RESULT 的监控 warning，继续执行原训练一次。依原工具返回保留真实作业号、输出和退出码，不把监控失败当提交失败，不据此重跑训练。此前提交响应不明的同一任务必须先核对实际作业，禁止猜测未提交后重试。原调用仍由已有权限、取消机制与执行编排负责。

### 训练代码的可选监控边界

按通用工具卡的可选监控边界隔离调用；已有 OptionalTrainingMonitor 可复用，但它是项目/技能辅助而不是 OneScience 公共 API，不要求复制新的执行资产。OneScience 的 import、MonitorConfig、MetricSpec 和 create_monitor 放进 factory；原生后端独立于这些类型。既有运行身份和输出目录在 factory 外准备，两个后端共用。factory 不能包含模型/数据初始化或训练计算。

有完整平台身份时，以 ONECODE_RUN_ID/ONECODE_ATTEMPT_ID 配置实际后端，使用平台注入的 ONECODE_TENSORBOARD_DIR 作为本次独立事件根目录；所有 rank 共用身份，不能每个 rank 自行产生不同 attempt。默认目录由平台直接采集，不手写 runtime.json，不为目录绑定增加报告动作。若完全独立运行，允许使用训练配置中的显式运行身份采集本地数据，但不得伪造平台绑定。特殊报告需要完整平台 task/run/attempt/target 和注入的 manifest 路径；缺少时跳过该报告并记录告警，禁止写空字符串身份的 runtime.json，禁止自行默认到共享 $ROOT/runtime.json。

使用适配器的 record_train/record_validation、start_phase/end_phase、flush/close 等监控调用。with monitor.stage(...) 仅包围测时，训练体异常必须继续向外传播。Loss 使用训练已有且口径正确的 scalar，不因监控改变通信、梯度、AMP、优化器、checkpoint 或早停逻辑。生命周期以 finally/with 关闭；close 的 closed/error/pending_records 与训练结果分别报告。OneScience 组件不可用时按任务卡使用已有原生 TensorBoard；两个后端均不可用且禁止安装时才标 unavailable。原生分支按真实能力报告，不声称高级指标或全局聚合完整。

默认目录初始化真实 writer 后即可写指标，不调用 publish_runtime 来完成目录绑定。只有实际自定义目录发现或 SCNet 子作业身份交接需要报告：自定义目录发现须在提交中显式配置 monitoring.runtime_manifest_path；已明确提供 monitoring.event_root 的目录也由平台直接绑定，不得由后续报告任意换绑。特殊报告复用已有 OptionalTrainingMonitor 辅助或本卡 usage 的标准函数，不自行拼装协议 JSON；裸 TrainingMonitor 没有 publish_runtime 方法。写入位置仅为实际执行环境注入的 ONECODE_RUNTIME_MANIFEST；原子写 onecode.training/v1、kind=training、taskId/runId/attemptId、executionTargetRef、eventRoot，以及有值时的真实 SLURM_JOB_ID/region。eventRoot 指向当前 attempt 中实际事件所在目录或其精确独立根目录；多 rank 不读取旧汇总代，不将 sources 原始分段当 TensorBoard 事件。不得按 latest、ls|tail、名称相似或旧日志选择目录。

### 当前采集、展示与按需诊断

默认采集直接使用平台已分配并授权的事件目录，不等待运行报告；标准事件产生后交给已有增量采集器和 TensorBoard。SCNet 子作业报告独立校验身份、目标、作业与目录，缺失或错误报告不能将外层启动器结果当成子作业结果，也不阻断已绑定默认目录的指标采集。自定义目录发现及已有历史记录继续按原报告规则校验。正常流程不额外执行 verify、最小点数检查或页面验收。

普通作业、未提交候选和准备失败项不伪装成已执行训练；已确认训练可以显示等待数据或采集失败。真实训练结果、事件写入、采集状态和页面状态分别报告，监控缺失不推断训练失败。

已有身份与目录绑定规则不因后端改变。历史页面读取平台已保存的真实执行关联及事件缓存；不手动导入旧训练，不扫描旧日志或按相似名称猜测。新训练用新 run/attempt；明确 retry/resume 才沿用 prior monitor 及所需 checkpoint，监控故障不自动触发重训。

用户明确要求验证或排查时，再检查指定运行的现有事件、runtime、metrics、缓存与展示状态；组件报告不代替页面证据，也不成为训练成功门槛。重启只继续已有采集，不重放训练提交。

## 执行与来源分离

执行目标保存提交事实，sources.metrics 指明指标读取连接和 eventRoot，sources.status 指明状态连接、scheduler/jobRef，sources.runtime 按需指明精确清单连接与 manifestPath。不能把三者等同于当前默认工作目录。来源在执行交接时确定，后续不能任意换接另一份指标流。

当前连接按账号引用管理；默认工作目录改变不重写已批准来源范围。凭据更新与主机/用户/端口目标改变分开处理，实际目标改变需重新确认，不按名称猜测换绑。来源授权由平台实施，Agent 不绕过校验。

## 缓存查看、诊断与修复

查看已有缓存只检查账号/工作区历史访问权限与缓存存在，不要求远端在线；继续采集则需要有效来源授权和连接。断网、改默认目录、删除连接不应被解释为缓存必然消失；权限撤销或缓存清理是另一类问题。

受管执行的 tracking 只读取原任务同步结果，未被原任务管理覆盖的执行保留必要状态核对；runtime 确认清单、metrics 采集独立诊断，分别看 lastSuccessAt/lastError/nextAt。状态查询失败不推断训练失败或采集失败，采集失败保留已有曲线；页面读取错误不等于远端没有事件。

control.paused 是持久意图：错误恢复不能解除暂停，暂停不停止训练。finalization 有收尾期限，超期明确报告数据可能不完整；已完成记录不因重启或新任务提交重新激活。租约、退避和过期结果保护属于平台，不由 Agent 再起后台同步器。

旧手动登记、绑定和来源编辑入口已移除。只读诊断可查询现有记录、运行报告及缓存；发现路径或连接问题时报告原因，并由获准的监控接入修改解决。不要直接改数据库、猜测新目录或重训来修复展示。

## 训练退出结果与重试

普通受管执行直接复用原任务状态和退出码，不要求为监控额外生成结束报告。需要特殊报告的执行可在当前身份清单结束时原子补写 trainingExitCode（0–255 整数）；0 表示训练成功，非零仅表示真实业务失败。监控缺失/verify waiting 不是非零训练结果。此类执行继续读取已确认清单以接收真实训练退出结果，结果一经确认不可改写。受管任务提交去重、不确定提交核对和重试准入由原提交流程负责；监控只维护自身身份及记录幂等，不额外决定是否重跑训练。SCNet completed 只是终态，不能单独证明训练成功；在已终止且无成功证据时明确 retry 可沿用 run、新建 attempt，已知训练成功则不能因监控问题重试。禁止把 retry 改 new 绕过拒绝。

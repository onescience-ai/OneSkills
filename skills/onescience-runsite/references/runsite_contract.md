# 运行站点契约

Runsite 保持 `runtime.execution_profile` 的三个字段 `run_site`、`execution_mode`、`access_mode`。`run_site` 为 `local` 或 `remote`。`execution_mode` 为 `slurm` 或 JSON `null`。本地 `access_mode` 为空字符串，远端取 `mcp`、`scnet` 或 `ssh`。

`runtime.cluster` 保存同一站点的 Slurm 候选队列数组。只有一个候选时也使用数组，直接执行时为 `null`。每项包含 `partition`、`gpu_type` 和作业参数 `nodes`、`gpus_per_node`、`cpus_per_task`、`memory`、`time_limit`、`ntasks_per_node`。`limits` 是已知的节点和卡数容量，`slurm_limits` 记录已查到的 `cpus_per_gpu`、每 CPU 或每节点主机内存限制和时限。`memory` 是该项资源组合的主机内存请求。当前没有空闲节点的可提交队列也保存。Runtime 在提交前选择本次的 `job_cluster`。Installer 管理 `runtime.conda`。

Runsite 回执中的队列事实对应首选候选，供现有站点绑定使用。Runtime 选定其他候选时使用该项自己的事实。SCNet 的平台队列使用已绑定的 `runtime.scnet`。模块和环境变量写入 `execution_target.modules` 和 `execution_target.env_vars`。DCU Slurm 模板内的两条 DTK 模块加载命令使用模板固定值。

`runtime.script.work_dir` 保存本端任务目录。SSH 选站将最终任务目录的绝对路径写入 `runtime.ssh.remote_work_dir`，平台选站写入 `runtime.scnet.remote_work_dir`。选站回执的 `execution_target.remote_work_dir` 使用同一个值，回执校验会比对两处路径。新任务未指定工作根时，使用目标用户的 `$HOME/workspace`。同一目标的任务续跑沿用已绑定目录。

`runsite_handoff` 成功时携带 `status`、`config_path`、`task_dir`、`execution_profile`、`target_identity`、`execution_target` 和 `site_facts`。适用时附 `deployment` 与 `deployment_evidence`。`site_facts` 绑定 `target_identity` 和 `scope`，记录已核实的事实、来源及适用范围。回执与配置使用同一目标。

自动选站同时在回执和 `runtime.shared_roots` 保存 `target_identity` 与 `roots`。每项分别记录 `path` 和 `source`，来源为 `site_config`、`target_environment`、`site_default` 或 `unset`。

`runtime.environment_profiles` 保存同一站点支持的直接安装与 Overlay Base。新版站点回执分别校验站点配置的 `config_sha256` 与本次选项的 `environment_selection_sha256`。Installer 按本次选择写入 `runtime.conda` 或 `runtime.overlay`。

同一任务以相同请求再次调用 `auto --input` 时，核对任务配置、请求指纹和本地目标身份后复用已绑定的站点回执。需要重查站点事实时使用 `--refresh-site`。Slurm 作业由 Runtime 在本次资源解析时查询分区状态和节点余量，随后渲染和提交消费同一份资源解析回执。

站点字段采用增量写入。遇到并发修改时重新读取配置并应用本次变更。保留其他所有者的字段，回执和探测记录按当前步骤交接。

# 远端站点

按已有配置和任务约束确认接入方式及调度模式，核验目标连接。平台接入通过实际可用的资源接口获取集群和队列。SCNet 有 `scnet_env` 引用时使用 `scnet_config.py --scnet-env <scnet_env> check-login`，同一任务沿用该凭证文件。SSH 使用 `ssh_config.py check` 或 `probe_remote_env.py` 做只读验证。软件环境交 Installer 校验。

## SSH 连接信息

需要输入连接信息时，使用宿主的 question 或用户输入工具显示 SSH 表单。字段包括 Host 别名、主机名或 IP、端口、用户名、私钥路径和远端工作目录。已有配置可用于预填，已登记别名可解析主机和用户。端口默认 22。可用密钥代理时允许留空私钥路径。

按提交的字段验证连接，失败时回传原因及需修正的字段。选择 Slurm 时，核对目标集群的调度器与分区。Windows 和其他远端执行的渠道顺序、续接和目录规则见自动选站流程。 [自动选站](runsite_interaction_flow.md)

## Installer 专用 SSH 配置

通过 `runsite_config.py auto --task-dir <任务根> --input <补配置请求文件>` 处理 `purpose=installer_ssh`。补配置请求单独保存。若已有业务目标，在弹窗中显示对应站点或集群，请用户选择该目标的 SSH 登录主机。

- 从 `~/.ssh/config` 及其 `Include` 枚举具体 `Host`。有候选即返回 `choose_remote_target`，单个候选也由用户选择。将所选别名作为 `selected_ssh_host` 重试同一请求。
- 无候选时返回 `ask_ssh_connection`，按已有表单收集 `ssh_connection`。端口默认 22，私钥路径可空。取消时提交 `cancelled=true`，保留原恢复点。
- 用 `ssh -G` 解析别名，再通过该别名执行轻量 SSH 验证。验证失败时反馈原因和可修正字段。验证通过后，将连接原子合并到 `<任务根>/.onescience/onescience.json` 的 `runtime.ssh`，返回同一配置路径。
- 任务尚未绑定时，`runtime.ssh` 保存连接信息。显式填写的工作根记录在 `installer_ssh_result.json`，由同一连接的自动选站使用。留空时按目标用户的 `$HOME/workspace` 选站。
- 任务已绑定时，沿用已选目标的任务目录，补齐 SSH 后更新站点回执中的配置摘要。如果提交了与现有绑定冲突的路径，通过自动选站的 `rebind_remote_directory` 显式更新。

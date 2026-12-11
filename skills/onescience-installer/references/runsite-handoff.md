# 工作流 - 运行站点配置交接

Installer 根据 handoff 的执行位置判断本地或远程。执行位置未知时，请编排器确认运行站点。远程操作以 `<任务目录>/.onescience/onescience.json` 为准。

## 触发条件

远程操作发现任务配置缺失、SSH 字段不完整、SSH 连接属于其他目标或连接失败时，返回 `partial`。`run-remote` 用 `installer_ssh_config_missing` 或 `installer_ssh_connection_failed` 报告原因。

## 处理步骤

1. 保存 `resume_target`、`resume_phase`、已知 `target_identity` 和原执行授权。
2. 通过[统一执行交接](../../onescience-orchestrator/references/execution_handoff_contract.md)向编排器回传 `purpose=installer_ssh`、`next_action=onescience-runsite`、任务目录、配置路径和原因。编排器正式派发 Runsite。
3. Runsite 返回待选择或待填写时，编排器通过宿主交互收集字段，再继续同一请求。成功后 Installer 重读同一配置并恢复原步骤。安装途中断开时，先检查目标环境的当前状态，再决定是否重试。

## 成功条件

收到 `success` 回执且任务配置包含已验证的 `runtime.ssh` 后，Installer 继续原本的检测、安装或验证。

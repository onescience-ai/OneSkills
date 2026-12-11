# 工作流 - 检测已有 OneScience

当 `onescience.json.runtime.conda` 缺失时，在 Runsite 绑定的目标上检查 `onescience` 和 `torch` 的安装记录。两个包均已安装即可通过环境发现。

1. 沿用 [目标侧探测及选择流程](task-environment-binding.md#探测与选择)。本地调用 `probe`，远端调用 `probe-remote`。使用 `--include-current` 将当前非 Conda Python 纳入后备候选。用户指定 Conda 环境时传入 `--require-env`。创建新环境时再使用 `backend_profiles.json.defaults.env_name`。
2. 探测成功后按 [写回流程](writeback-conda-state.md) 保存返回的完整 `conda` 对象。启用 Conda 时，把 `env_name`、`env_prefix` 和按绝对路径激活的 `activate_script` 写入任务 `onescience.json` 的 `runtime.conda`，返回 `install_state=conda_env_ready`。当前非 Conda Python 通过检查时返回 `install_state=current_env_ready`。随后按 [工作区路径发现](workspace-model-path-discovery.md) 检测模型和数据路径并交回上游。
3. 返回 `needs_selection` 时续接同一目标的环境选择。探测返回 `failed` 时先诊断并按结果重试。
4. 确认没有可用环境时，报告检测结果。按现有安装授权进入 [Conda 安装分支](install-onescience-conda.md)，需要确认时在交互模式询问是否创建以及环境名，自主模式按 `SKILL.md` 的授权规则处理。用户拒绝时返回 `install_state=no_environment_user_declined`。

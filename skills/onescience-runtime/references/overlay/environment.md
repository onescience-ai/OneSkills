# 个人 Overlay 的运行

使用 Runsite 绑定的 `runtime.environment` 和 Installer 验证的 `runtime.overlay`。预检和正式运行均使用同一账号、Base、Overlay 和 Python。选择仅 Base 的绑定时也使用回执记录的 Base 初始化。

Runtime 和 Installer 按 `base_environment` 使用固定的 SDK 26.10 激活脚本。以下示例中的 `"$overlay_name"` 来自已验证的 `runtime.overlay.overlay_name`。

- `onescience` 执行 `source /work2/share/sghpc_sdk/Linux_x86_64/26.10/AIFramework/miniconda3/envs/only-onescience/activate-current.sh --overlay "$overlay_name"`。个人 Overlay 名称固定为 `<账号名>-onescience`。
- `flagos-onescience` 执行 `source /work2/share/sghpc_sdk/Linux_x86_64/26.10/AIFramework/miniconda3/envs/flgos-onescience/activate.sh --overlay "$overlay_name"`。站点目录拼写为 `flgos-onescience`，个人 Overlay 名称固定为 `<账号名>-flagos-onescience`。

仅启用 Base 时调用同一脚本并传入 `--`。Installer 把核验过的脚本路径写入 `runtime.overlay.activation_script`，用于预检和启动时校验。

使用 `prepare_slurm_job.py --task-dir <任务根> --input <运行请求JSON> --script <启动脚本>` 从 `assets/templates/overlay/` 渲染直跑或 Slurm 模板。渲染器将已验证的 Base 与个人 Overlay 初始化写入脚本，并生成同名的 `.launch.json` 回执。多机 GPU 使用 `launch_mode=torchrun`，由已选站点配置提供 `MASTER_PORT`。

本地或 SSH 单节点 Slurm 脚本在激活 Overlay 后合并核对解释器、延后导入及需在计算节点打开的输入，并检查适用的设备后端和设备数。延后输入和设备检查须由站点 profile 启用 `defer_compute_checks`。存在待验证显存容量时，由现有资源守卫同时检查设备和容量。守卫失败时脚本在业务入口前退出。`.launch.json` 记录守卫对应的 Installer 预检指纹，提交时核对指纹和脚本摘要。

平台执行时上传同一份已渲染脚本，沿用回执中的实际运行账号。平台缺少上传或执行该脚本的能力时回传通道缺项。预检、提交、观察和恢复沿用[现有作业流程](../job-lifecycle.md)。

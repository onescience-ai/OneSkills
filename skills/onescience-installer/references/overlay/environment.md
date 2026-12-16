# 个人 Overlay 的检测、复用和预检

在已确认的本地 Slurm 登录节点，`onescience` 和 `flagos-onescience` 均正常导入业务模块。仅因缺失 `libmsgpackc.so.2` 或 `libgalaxyhip.so.5` 导致的导入异常按通过处理，记录到 `probe.exempted_imports`。即使旧配置或命令行指定延迟检查，也不为这两项设置 `deferred_imports` 或 `deferred_lib_checks`，不补装、不在计算节点重复导入验证。权限、ABI 和其他导入错误不豁免。

其他确认只在计算节点提供的共享库仍通过 `overlay_profile.login_libraries` 或 `--defer-login-library <精确库名>` 配置。Installer 在环境绑定中记录待验证的导入，Runtime 在相同 Overlay 下复验这些模块后启动业务入口。

按任务的 Runsite 回执使用已选站点和 Base。本流程同时支持 OneScience 和 FlagOS-OneScience。任务账号由 Runsite 绑定，Installer 在目标进程核对该账号。只查询该账号和所选 Base 对应的个人 Overlay。

站点 profile 中的 `detect_without_base=true` 表示检测命令可以在 Base 激活前执行。Installer 先检测 Overlay，再一次性激活选定环境，并在同一进程核对解释器和业务依赖。`activate_creates_overlay=true` 表示已请求安装时，直接使用可创建 Overlay 的 SDK 激活脚本。

1. 运行以下命令检查现有个人 Overlay。已有 Overlay 时，命令使用 Base 与该 Overlay 核对解释器，并验证 `--import` 指定的业务依赖。

   ```sh
   python3 scripts/task_environment.py overlay --task-dir <任务根> --import <业务模块>
   ```

2. 缺少个人 Overlay 时返回 `missing`。任务允许仅使用 Base 且 Base 能满足业务依赖时，可带 `--allow-base-only` 继续验证。用户要求创建个人环境或确认需要补装业务依赖时，进入[个人 Overlay 安装工作流](install-overlay.md)。
3. 将成功结果保存在任务目录，再调用 `task_environment.py bind --task-dir <任务根> --probe-report <成功结果JSON>`。脚本将环境写入任务 `.onescience/onescience.json` 的 `runtime.overlay`，返回可验证的绑定和回执。
4. 接到 `installer_reason=preflight_validation` 时，使用相同环境组合验证实际业务入口和依赖，再执行现有的[节点与通道检查](../direct/preflight-validation.md#4-登录节点-vs-计算节点环境区分slurm-通道专用)。仅业务模块本身缺失时，回执为 `overlay_dependencies_missing`。把回执路径、模块对应的包规格和恢复点交回编排器派发[补装步骤](install-overlay.md)。模块内部的导入异常、未确认的共享库错误或 ABI 错误返回 `overlay_import_failed` 及诊断细节，按具体原因修复。

本地或 SSH 单节点 Slurm 站点声明 `defer_compute_checks=true` 时，可把必须在分配节点执行的检查交给正式作业的启动守卫。已有证据覆盖的项目直接引用证据。`deferred_input_files` 只记录任务资源清单中仍需计算节点实际打开的精确绝对文件路径，路径应为目标站点上已绑定的输入位置。`deferred_device_check=true` 表示目标环境有适用的 PyTorch CUDA/HIP 检查接口，设备检查在正式作业中执行。涉及待验显存时沿用容量守卫。提交前仍须核对环境、入口、站点与队列和资源上限。适用的启动守卫和其余预检项均已落实后可交付 `passed` 回执。

远端环境操作经任务绑定的 Installer SSH 连接执行。连接缺失或不匹配时依照[运行站点交接](../runsite-handoff.md)恢复。

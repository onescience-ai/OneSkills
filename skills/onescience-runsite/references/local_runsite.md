# 本地运行站点

按任务约束选择直接执行或本地 Slurm。直接执行使用 `local / null / ""`，本地 Slurm 使用 `local / slurm / ""`。选择 Slurm 时，只读核验调度器与分区能力。工作目录使用任务目录。

编排器派发时使用 `runsite_config.py auto --task-dir <任务根> --input <请求文件>`，生成任务配置及正式回执。用户明确要求在本机用 CPU 直跑时，请求携带 `user_cpu_request: local_cpu`、`run_site: local` 和 `accelerator_kind: cpu`，以及已知的 CPU 与内存最低需求。单独维护站点配置时可用 `runsite_config.py --config-path <配置路径> generate --run-site local`。训练和推理按自动选站流程核对当前设备与任务需求。 [自动选站](runsite_interaction_flow.md)

`runsite_config.py detect-hardware` 先尝试 `rocm-smi` 和 `hy-smi`。发现 DCU 即结束，DCU 探测为空时尝试 `nvidia-smi`。设备工具均未识别出加速器时读取 Linux `/sys/class/drm/renderD*/device/uevent`，按 `hycu` 驱动和 PCI 地址统计 `physical_device_count`。`detection_source=sysfs` 表示节点物理设备清单，可通过站点回执的 `local_hardware` 查看。直跑容量判断使用当前进程可见设备及其空闲显存。

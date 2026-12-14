# Execute SSH SLURM

有持久化业务身份时，渲染并上传脚本后按 [作业生命周期](job-lifecycle.md) 提交。查询与回收沿原主机和作业身份。

当 `execution_channel=ssh_slurm` 时读取本文件。

## Inputs

- `execution_channel=ssh_slurm`
- `submission_target`
- `runtime.environment.mode`
- `runtime.conda`（`direct` 模式）或 `runtime.overlay`（`overlay` 模式）
- `execution_target.modules`
- `runtime.script.work_dir`
- `runtime.script.code_path`
- `runtime.script.job_name`
- `runtime.ssh.work_dir`
- `runtime.ssh.*`
- `runtime.cluster.*`
- `job_cluster`、`resource_requirements`（按 [作业资源契约](contract.md#slurm-作业资源) 合并并校验）
- `runtime.target.*`
- `execution_target.env_vars`
- `evidence.preflight`

## Entry Gate

进入本执行分支前必须已有当前轮次 preflight 证据（来自 installer 的 `preflight_result`）：`preflight_passed=true`、`execution_readiness=ready`、`evidence.preflight.status=passed`。任一缺失或失败时，不得上传脚本或通过 SSH 调用远端 `sbatch`，必须回到 `preflight` 重新委托 `onescience-installer`（`installer_reason=preflight_validation`）执行环境就绪预检。

## Steps

1. 先确定本地测试目录 `work_dir`，优先取 `runtime.script.work_dir`。
2. 先在本地生成 `run_job.slurm`：`ssh_slurm` 必须先根据目标硬件选择唯一模板，CPU 匹配 `./assets/templates/<mode>/slurm_cpu.sh`，DCU 匹配 `./assets/templates/<mode>/slurm_dcu.sh`，GPU 匹配 `./assets/templates/<mode>/slurm_gpu.sh`；仅当预检已明确是多机多卡 torchrun 入口时，才允许改用 `./assets/templates/<mode>/slurm_gpu_multinode_torchrun.sh`。选定模板后，将预检通过的 `job_cluster` 映射到 `cluster.*`，其余字段由 `runtime.target.*`、`execution_target.modules`、`runtime.script.*`、`execution_target.env_vars` 和 `runtime.conda.enabled` 渲染。随后按 [资源解析](job-resource-resolution.md) 挂接必要的容量守卫，sidecar 随脚本交接，提交时传 `resource_resolution_path`。
3. 使用 `execution_target.remote_work_dir` 与 `runtime.ssh.remote_work_dir` 绑定的最终任务目录。已有旧配置没有 Runsite 回执时，沿用其旧目录约定。
4. 按任务清单保留输入的相对路径。共享执行目录下，入口、启动回执和输出路径包含任务、步骤和尝试标识。
5. 创建选定的远端任务目录并上传输入，保留文件相对路径。
6. `direct` 模式按 `runtime.conda.enabled` 决定是否在脚本中加入 `runtime.conda.activate_script`。`overlay` 模式写入[已验证的初始化片段](overlay/environment.md)，在目标节点加载。
7. DCU 脚本使用 `prepare_slurm_job.py` 渲染初始化。直接安装模式沿用模板的 DTK 模块。Overlay 模式加载 Runsite 回执中的模块。DCU 设备检查与训练在同一远端 Slurm 脚本内使用同一解释器和环境初始化。
8. 按 [输入清单](job-resource-resolution.md#输入与完成) 核对远端真实数据、权重和变换路径，上传 `run_job.slurm` 到同一远端目录。
9. 提交前在远端测试目录创建 `logs/`；SLURM 的 `#SBATCH -o logs/%j.out` / `#SBATCH -e logs/%j.err` 会在脚本正文执行前打开日志文件，因此该目录必须先存在。
10. 托管作业把已上传脚本及远端目录交生命周期工具提交。将 Runsite 的 `execution_target.ssh_destination` 写到生命周期 `target.host`，并从 `runtime.ssh` 传入 `target.ssh_port` 和可选的 `target.ssh_identity_file`。上传、提交和回收均使用同一连接。旧版同步路径通过 SSH 执行 `sbatch run_job.slurm`。
11. 托管作业查询原运行记录。旧版同步路径使用远端 `squeue` / `sacct` 轮询。
12. 将远端作业日志下载到已绑定的本地日志目录，回执用 `local_log_dir` 返回实际路径。
13. 若远端 `sbatch`、`squeue`、`sacct` 或作业日志反馈 partition、GRES、`gpus_per_node`、`memory`、CPU、node 或 time limit 不可用，读取 `./references/slurm-resource-retry.md`，通过同一 SSH host 探测远端可用资源，临时重渲染并重新上传 `run_job.slurm` 后按预算重试；不要用本地 SLURM 信息替代远端证据，也不要直接写回 `onescience.json`。
14. 若资源探测后仍找不到兼容 partition 或资源，或调整会改变用户明确要求的并行规模，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
15. 若发现是 SSH 连接字段缺失、`runtime.ssh.work_dir` 错误、入口路径不对、module 名称写错等非资源类配置问题，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
16. 若远端执行阶段暴露出 conda 不可用、解释器缺失、缺包、OneScience/torch 不可导入或分布式运行时未就绪，暂停当前执行尝试并向编排器返回 Installer 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。installer verify 成功后回到 `preflight` 并继续原测试任务。

## Upload Example

### 本地目录 `tests/run01`

- 本地：`tests/run01/code/train.py`
- 远端：`~/oneskills-test/run01/code/train.py`
- 本地：`tests/run01/run_job.slurm`
- 远端：`~/oneskills-test/run01/run_job.slurm`

### 提交与下载

```bash
ssh user@host "cd ~/oneskills-test/run01 && mkdir -p logs && sbatch run_job.slurm"
ssh user@host "squeue -u user"
ssh user@host "sacct -j <job_id>"
mkdir -p tests/run01/logs
rsync -a user@host:~/oneskills-test/run01/logs/ tests/run01/logs/
```

## Output

至少产出：

- `submission_state`
- `execution_state`
- `job_id`
- `submission_target`
- `local_log_dir`
- `synced_logs`
- `log_state`
- `sync_status`
- `evidence.execute`

## Rules

- 远程意图优先，不要在本地运行业务脚本替代远端验证。
- 不要在 execute 阶段重新猜测 SSH Host、partition 或工作目录。
- 只有远端 SLURM 反馈明确指向调度资源问题时，才允许按 `slurm-resource-retry.md` 临时调整 partition、`gpus_per_node`、memory 或其它资源并重试；所有调整必须记录在 `evidence.execute.slurm_adjustments`。
- 不要把临时资源覆盖直接写回 `onescience.json`；若调整后运行成功，最终输出建议用 `onescience-runsite` 持久化。
- 自动委托 runsite/installer 成功解除阻断后，不要把修复结果作为最终输出；必须恢复 runtime 阶段并重新尝试执行原测试任务，且保持远程执行边界。
- 若预检未确认 SSH 信息齐备，不要继续执行本工作流。

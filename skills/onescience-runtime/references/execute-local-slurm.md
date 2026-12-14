# Execute Local SLURM

有持久化业务身份时，渲染模板后按 [作业生命周期](job-lifecycle.md) 提交和观察，以同一尝试记录的回执为准。

当 `execution_channel=local_slurm` 时读取本文件。

## Inputs

- `execution_channel=local_slurm`
- `submission_target`
- `runtime.environment.mode`
- `runtime.conda`（`direct` 模式）或 `runtime.overlay`（`overlay` 模式）
- `execution_target.modules`
- `runtime.script.work_dir`
- `runtime.script.code_path`
- `runtime.script.job_name`
- `runtime.cluster.*`
- `job_cluster`、`resource_requirements`（按 [作业资源契约](contract.md#slurm-作业资源) 合并并校验）
- `runtime.target.*`
- `execution_target.env_vars`
- `evidence.preflight`

## Entry Gate

进入本执行分支前必须已有当前轮次 preflight 证据（来自 installer 的 `preflight_result`）：`preflight_passed=true`、`execution_readiness=ready`、`evidence.preflight.status=passed`。任一缺失或失败时，不得生成 `run_job.slurm` 或调用 `sbatch`，必须回到 `preflight` 重新委托 `onescience-installer`（`installer_reason=preflight_validation`）执行环境就绪预检。

## Steps

1. 先确定测试目录 `work_dir`，优先取 `runtime.script.work_dir`。
2. 在测试目录生成 `run_job.slurm`：`local_slurm` 必须先根据目标硬件选择唯一模板，CPU 匹配 `./assets/templates/<mode>/slurm_cpu.sh`，DCU 匹配 `./assets/templates/<mode>/slurm_dcu.sh`，GPU 匹配 `./assets/templates/<mode>/slurm_gpu.sh`；仅当预检已明确是多机多卡 torchrun 入口时，才允许改用 `./assets/templates/<mode>/slurm_gpu_multinode_torchrun.sh`。选定模板后，将预检通过的 `job_cluster` 映射到 `cluster.*`，其余字段由 `runtime.target.*`、`execution_target.modules`、`runtime.script.*`、`execution_target.env_vars` 和 `runtime.conda.enabled` 渲染。随后按 [资源解析](job-resource-resolution.md) 挂接必要的容量守卫，sidecar 随脚本交接，提交时传 `resource_resolution_path`。
3. `direct` 模式按 `runtime.conda.enabled` 决定是否在脚本中加入 `runtime.conda.activate_script`。
4. `overlay` 模式使用[已验证的初始化片段](overlay/environment.md)，在设备检查和业务启动前完成加载。
5. DCU 脚本使用 `prepare_slurm_job.py` 渲染初始化。直接安装模式沿用模板的 DTK 模块。Overlay 模式加载 Runsite 回执中的模块。DCU 设备检查与训练在同一 Slurm 脚本内使用同一解释器和环境初始化。
6. 在 `work_dir` 中先创建 `logs/`。托管作业通过生命周期工具提交，旧版同步路径执行 `sbatch run_job.slurm`。日志由 Slurm 在脚本执行前打开。
7. 托管作业通过运行记录观察和回收，旧版路径使用 `squeue` / `sacct`。
8. 从本地绑定的日志目录读取本次作业的 `*.out` 和 `*.err`。回执用 `local_log_dir` 返回实际路径。
9. 若 `sbatch`、`squeue`、`sacct` 或作业日志反馈 partition、GRES、`gpus_per_node`、`memory`、CPU、node 或 time limit 不可用，读取 `./references/slurm-resource-retry.md`，探测可用资源，临时重渲染 `run_job.slurm` 并按预算重试；不要直接写回 `onescience.json`。
10. 若资源探测后仍找不到兼容 partition 或资源，或调整会改变用户明确要求的并行规模，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
11. 若发现是 `work_dir` 缺失、入口脚本路径错误、module 名称写错等非资源类配置问题，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
12. 若执行中暴露出 conda/解释器不可用、缺包、OneScience/torch 不可导入、分布式运行时未就绪等环境问题，暂停当前执行尝试并向编排器返回 Installer 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。installer verify 成功后回到 `preflight` 并继续原测试任务。

## Run Example

### 生成脚本并提交

```bash
cd tests/run01
mkdir -p logs
cat > run_job.slurm <<'EOF'
#SBATCH -p hpctest01
#SBATCH -N 1
#SBATCH --gres=dcu:1
...
EOF
sbatch run_job.slurm
```

### 结果落盘

```bash
mkdir -p logs
cp *.out *.err logs/
```

## Output

至少产出：

- `submission_state`
- `execution_state`
- `job_id`
- `local_log_dir`
- `synced_logs`
- `log_state`
- `sync_status`
- `evidence.execute`

## Rules

- 不要在 execute 阶段重新选择执行通道。
- 只有 SLURM 反馈明确指向调度资源问题时，才允许按 `slurm-resource-retry.md` 临时调整 partition、`gpus_per_node`、memory 或其它资源并重试；所有调整必须记录在 `evidence.execute.slurm_adjustments`。
- 不要把临时资源覆盖直接写回 `onescience.json`；若调整后运行成功，最终输出建议用 `onescience-runsite` 持久化。
- 自动委托 runsite/installer 成功解除阻断后，不要把修复结果作为最终输出；必须恢复 runtime 阶段并重新尝试执行原测试任务。
- 若预检未确认 `sbatch/squeue/sacct` 可用，不要继续执行本工作流。

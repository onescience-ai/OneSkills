# Execute Local Direct

有持久化业务身份时，把已渲染脚本交 [作业生命周期](job-lifecycle.md) 管理启动与观察。

当 `execution_channel=local_direct` 时读取本文件。

## Inputs

- `execution_channel=local_direct`
- `submission_target`
- `runtime.environment.mode`
- `runtime.conda`（`direct` 模式）或 `runtime.overlay`（`overlay` 模式）
- `execution_target.modules`
- `runtime.script.work_dir`
- `runtime.script.code_path`
- `execution_target.env_vars`
- `evidence.preflight`

## Entry Gate

进入本执行分支前必须已有当前轮次 preflight 证据（来自 installer 的 `preflight_result`）：`preflight_passed=true`、`execution_readiness=ready`、`evidence.preflight.status=passed`。任一缺失或失败时，不得生成或执行 `run_job.sh`，必须回到 `preflight` 重新委托 `onescience-installer`（`installer_reason=preflight_validation`）执行环境就绪预检。

## Steps

1. 先确定本地测试目录 `work_dir`：优先取 `runtime.script.work_dir`，缺失时回退到 `runtime.script.code_path` 所在目录。
2. 在测试目录使用 `./assets/templates/<mode>/local_direct.sh` 渲染 `run_job.sh`，按任务绑定的环境模式组装初始化。
3. 按 `execution_target.modules` 的顺序逐个执行 `module load <module>`；例如：
   - `module load sghpc-mpi-gcc/26.3`
   - `module load sghpcdas/25.6`
4. `direct` 模式在 `runtime.conda.enabled=true` 时执行 `runtime.conda.activate_script`。未启用 Conda 时使用已核验的当前解释器。
5. `overlay` 模式执行[已验证的初始化片段](overlay/environment.md)，然后在任务目录启动入口。
6. 加速任务沿用 Installer 在 `evidence.gpu_info` 核验的设备绑定。进入 `work_dir` 后按作业身份选启动方式。托管作业把已生成的脚本交作业生命周期工具，旧版同步任务直接执行其既有入口。
7. 记录 stdout/stderr、退出码、产物文件和日志目录。
8. stdout/stderr 使用已绑定的本地日志目录。业务产物按入口的输出路径写入。
9. 若发现是配置缺失、`work_dir` 不存在、脚本路径不对、`execution_target.modules` 里引用了错误 module 名称等配置问题，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
10. 若执行中出现 `python: command not found`、`ModuleNotFoundError`、`ImportError`、缺包、OneScience/torch 不可导入或分布式运行时未就绪，暂停当前执行尝试并向编排器返回 Installer 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。installer verify 成功后回到 `preflight` 并继续原测试任务。

## Run Example

以下启动命令用于旧版同步路径。托管作业按步骤 6 选用生命周期入口。

### 无 conda 环境

```bash
module load sghpc-mpi-gcc/26.3
module load sghpcdas/25.6
cd tests/run01
cat > run_job.sh <<'EOF'
#!/bin/bash
bash run_test.sh
EOF
mkdir -p logs
bash run_job.sh > >(tee logs/stdout.log) 2> >(tee logs/stderr.log >&2)
```

### 需要切换 conda 环境

```bash
module load sghpc-mpi-gcc/26.3
module load sghpcdas/25.6
source ~/.bashrc && conda activate onescience311
cd tests/run01
cat > run_job.sh <<'EOF'
#!/bin/bash
python train.py
EOF
mkdir -p logs
bash run_job.sh > >(tee logs/stdout.log) 2> >(tee logs/stderr.log >&2)
```

## Output

通过正式执行回执引用本地运行身份、日志、退出状态与实际产物。适用预算时分别报告实测墙钟和设备分配，记录计量来源与已知缺口。

至少产出：

- `submission_state=submitted` 或 `failed`
- `execution_state=running` / `completed` / `failed`
- `log_state`
- `local_log_dir`
- `synced_logs`
- `sync_status`
- `evidence.execute`

## Rules

- 不要在 execute 阶段补装环境。
- 若用户原始意图是远程执行，不要误走本工作流。
- 自动委托 runsite/installer 成功解除阻断后，不要把修复结果作为最终输出；必须恢复 runtime 阶段并重新尝试执行原测试任务。
- 本工作流只回答“本地直接运行是否已执行、当前状态如何、日志落到哪里”。

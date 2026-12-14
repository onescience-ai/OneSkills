# Execute SSH Direct

有持久化业务身份时，按现有流程上传脚本后，将实际远端目录和连接绑定到 [作业生命周期](job-lifecycle.md)，由它启动。

当 `execution_channel=ssh_direct` 时读取本文件。

## Inputs

- `execution_channel=ssh_direct`
- `submission_target`
- `runtime.environment.mode`
- `runtime.conda`（`direct` 模式）或 `runtime.overlay`（`overlay` 模式）
- `execution_target.modules`
- `runtime.script.work_dir`
- `runtime.script.code_path`
- `runtime.script.job_name`
- `runtime.ssh.work_dir`
- `runtime.ssh.*`
- `execution_target.env_vars`
- `evidence.preflight`

## Entry Gate

进入本执行分支前必须已有当前轮次 preflight 证据（来自 installer 的 `preflight_result`）：`preflight_passed=true`、`execution_readiness=ready`、`evidence.preflight.status=passed`。任一缺失或失败时，不得上传文件或通过 SSH 执行业务脚本，必须回到 `preflight` 重新委托 `onescience-installer`（`installer_reason=preflight_validation`）执行环境就绪预检。

## Steps

1. 先确定本地测试目录 `work_dir`，优先取 `runtime.script.work_dir`，缺失时回退到 `runtime.script.code_path` 所在目录。
2. 在本地测试目录使用 `./assets/templates/<mode>/local_direct.sh` 渲染 `run_job.sh`，按任务绑定的环境模式组装初始化。
3. 使用 Runsite 绑定的 `execution_target.remote_work_dir` 或 `runtime.ssh.remote_work_dir` 作为最终任务目录。单独使用旧配置时按原目录约定解析 `runtime.ssh.work_dir`。
4. 旧配置以本地测试目录的最后一级名称作为远端任务子目录名。
5. 创建最终远端任务目录，按本次清单上传入口和输入。共享目录下入口和输出路径包含任务、步骤与尝试标识。上传、提交和回收沿用同一 SSH 目标、端口和密钥引用，向生命周期工具提供 `target.ssh_port` 和适用的 `target.ssh_identity_file`。
6. `direct` 模式在启用 Conda 时写入 `runtime.conda.activate_script`。 `overlay` 模式写入[已验证的初始化片段](overlay/environment.md)，由目标账号在远端加载。
7. 如果 `execution_target.modules` 非空，把每个 `module load <module>` 也按顺序写进远端脚本。
8. 托管作业把已上传脚本和远端目录交生命周期工具。旧版同步路径通过 SSH 进入上传目录执行 `bash run_job.sh`。
9. 记录远端 stdout/stderr、退出码、产物文件和日志目录。
10. 将远端作业日志下载到已绑定的本地日志目录，回执用 `local_log_dir` 返回实际路径。
11. 若发现是 SSH 连接字段缺失、`runtime.ssh.work_dir` 错误、远端工作目录不可写、入口路径不对、module 名称写错等配置问题，暂停当前执行尝试并向编排器返回 Runsite 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。runsite 成功后回到 `discover` 并继续原测试任务。
12. 若远端执行阶段暴露出 conda 不可用、解释器缺失、缺包、OneScience/torch 不可导入或分布式运行时未就绪，暂停当前执行尝试并向编排器返回 Installer 依赖建议、原作业引用与恢复位置；已有授权不因交接再次确认。installer verify 成功后回到 `preflight` 并继续原测试任务。

## Run Example

### 本地目录 `tests/run01`

- 本地：`tests/run01/code/train.py`
- 远端：`~/oneskills-test/run01/code/train.py`
- 本地：`tests/run01/run_job.sh`
- 远端：`~/oneskills-test/run01/run_job.sh`

### 无 conda 环境

本地生成并上传的 `run_job.sh` 示例：

```bash
#!/bin/bash
set -euo pipefail

module load sghpc-mpi-gcc/26.3
module load sghpcdas/25.6

cd ~/oneskills-test/run01
mkdir -p logs
bash run_test.sh > >(tee logs/stdout.log) 2> >(tee logs/stderr.log >&2)
```

远端执行与日志下载：

```bash
ssh user@host "mkdir -p ~/oneskills-test/run01"
rsync -a tests/run01/ user@host:~/oneskills-test/run01/
ssh user@host "cd ~/oneskills-test/run01 && bash run_job.sh"
mkdir -p tests/run01/logs
rsync -a user@host:~/oneskills-test/run01/logs/ tests/run01/logs/
```

### 需要切换 conda 环境

本地生成并上传的 `run_job.sh` 示例：

```bash
#!/bin/bash
set -euo pipefail

module load sghpc-mpi-gcc/26.3
module load sghpcdas/25.6
source ~/.bashrc && conda activate onescience311

cd ~/oneskills-test/run01
mkdir -p logs
python train.py > >(tee logs/stdout.log) 2> >(tee logs/stderr.log >&2)
```

远端执行与日志下载：

```bash
ssh user@host "mkdir -p ~/oneskills-test/run01"
rsync -a tests/run01/ user@host:~/oneskills-test/run01/
ssh user@host "cd ~/oneskills-test/run01 && bash run_job.sh"
mkdir -p tests/run01/logs
rsync -a user@host:~/oneskills-test/run01/logs/ tests/run01/logs/
```

## Output

至少产出：

- `submission_state`
- `execution_state`
- `submission_target`
- `local_log_dir`
- `synced_logs`
- `log_state`
- `sync_status`
- `evidence.execute`

## Rules

- 远程意图优先，不要在本地运行业务脚本替代远端验证。
- 不要在 execute 阶段重新猜测 SSH Host 或工作目录。
- 不要读取或执行 SLURM 分支，也不要要求 `runtime.cluster.*` 字段齐备。
- 自动委托 runsite/installer 成功解除阻断后，不要把修复结果作为最终输出；必须恢复 runtime 阶段并重新尝试执行原测试任务，且保持远程执行边界。
- 若预检未确认 SSH 信息齐备，不要继续执行本工作流。

# prepare_inputs

默认暂存 `example/gpumd_static/{run.in,model.xyz}` 及相邻 `example/nep_train/nep.txt` 的布局；自有 `--case-dir` 必须有前两个输入，且从该目录能解析 `run.in` 的 `potential` 文件。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

下载来源（仅缺包或用户要求重新下载时使用），获取与同级解压遵循 [共用包准备规则](#package_preparation)：

```bash
curl -f -C - -o GPUMD-v4.6.dtk2604-09Apr2026.tar.gz "$PACKAGE_URL"
```

此包提供 `env.sh`、`bin/gpumd`、`example/gpumd_static/{run.in,model.xyz}` 与 `example/nep_train/nep.txt`。默认算例的 `run.in` 引用相邻 `../nep_train/nep.txt`，并包含一次最小的 `run 1`；适配器保留目录关系复制输入，生成脚本位于包旁 `<包目录名>-verify/gpumd_static/`。该算例还含最小化步骤，不能把它等同于完整应用性能测试。仅支持单 DCU。

# launch

在算例目录由 `srun` 调用包内 `bin/gpumd`，程序从当前工作目录读取 `run.in` 和 `model.xyz`。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认先 `module use /work2/share/sghpc_sdk/modulefiles/`，加载 `sghpc-mpi/26.10-gcc` 和 `compiler/dtk/26.04`，随后 source 包内 `env.sh`。模块不存在时先检查 `module avail`，再明确传 `--modulepath`、`--mpi-module`、`--dtk-module`；不要直接加载包含代理凭据或模块重置的外部构建脚本。`--check` 只检查模块和动态库。

# cluster_execution

当前适配器限定单节点单 DCU；加载包所需站点 MPI、DTK 和 `env.sh`。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `gpumd-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app gpumd --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app gpumd --dcus 1 --partition "$PARTITION" --submit
```

从 `Submitted batch job` 回显取得 `JOB_ID`；工作目录以 `Case and work directory` 回显为准。查看排队状态、终态和退出码，并读取该目录的 `slurm-<job_id>.out`：

```bash
squeue -j "$JOB_ID"
sacct -j "$JOB_ID" --format=JobID,State,ExitCode
```

排队中或尚无终态时只报告阶段状态并保留作业号；取消、预检成功或提交成功均不代表验证通过。只有 `COMPLETED`、`0:0` 与本次产物均符合下列条件时才报告通过；只登记实际存在的绝对产物路径。

## rerun_and_archive

重跑前从 `slurm-<旧作业号>.out` 或结果中的作业号标记确认旧作业，无法唯一识别时核实后提供 `--previous-job-id`。先以保持状态提交新作业，再新建 `run_<旧作业号>/`，复制输入及其他非结果文件，移入适配器标记的旧结果和 Slurm 日志，成功才释放作业。不得覆盖已有快照或嵌套 `run_*`；归档或释放失败时取消保持的作业并报告可能残留的快照。重启计算前核实是否依赖会被归档的旧结果，不能静默移走所需输入。

除归档或释放失败回滚本次保持作业外，仅在用户明确要求停止时取消本次启动的作业。

# result_inspection

## result_location

默认 `<包目录名>-verify/gpumd_static/`，或显式 `--case-dir`。

## artifacts_to_inspect

检查 `gpumd-verify.log` 和 `thermo.out`；自有算例再查其 `run.in` 要求的输出。

## completion_checks

确认最小化及短运行完成、热力学输出为本次生成且非空，日志无致命错误。自有算例按其运行长度和预期输出检查。

提交后核对本次 `squeue`、`sacct` 状态与退出码及 `slurm-作业号.out`、`gpumd-verify.log`、`thermo.out` 等实际输出。终态成功且结果非空、无致命错误时才能报告运行验证通过；自有算例按其具体判据验收。

# troubleshooting

启动前检查势文件相对路径及元素匹配，库缺失时重新核对站点模块；不要用旧 `thermo.out` 或相邻 NEP 训练目录推断本次成功。

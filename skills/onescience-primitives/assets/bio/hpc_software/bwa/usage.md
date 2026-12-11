# prepare_inputs

默认包内 `examples/` 中取 `target_batch.fasta`、对应索引和 `SRR949537_10000.fastq`，复制到包旁工作目录。自有文件放在 `--case-dir`，用 `--reference`、`--reads` 传该目录内文件名并核对读长和索引。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，从授权渠道取得对应版本的精确地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载地址变量由授权渠道提供。

下载来源与同级解压遵循 [共用包准备规则](#package_preparation)：

```bash
curl -f -C - -o bwa-v0.1.dtk2604-09Apr2026.tar.gz "$PACKAGE_URL"
```

包内有 `env.sh`、`bin/bwa-gasal2`、`examples/target_batch.fasta` 的 `.amb/.ann/.bwt/.pac/.sa` 索引及 `SRR949537_10000.fastq`。默认复制到包旁 `<包目录名>-verify/`；根据第一个 FASTQ 记录确定 `gase_aln -l` 的读长，命令输出 `bwa-verify.sam`、`bwa-verify.log` 及专用时间文件。自有 FASTQ 若读长不一致，需另行核实算法参数，不能把首条读长当作全文件保证。

# launch

在计算节点运行 `bwa-gasal2 gase_aln -t <CPU数> -l <读长> -f bwa-verify-time.txt <参考FASTA> <FASTQ>`，将标准输出写入 `bwa-verify.sam`，错误流写入 `bwa-verify.log`。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认加载 `module use /work2/share/sghpc_sdk/modulefiles/`、`sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04` 和包内 `env.sh`。此包需要 DTK 的 `libcudart.so.12` 兼容库，默认从 `DTKROOT/cuda/cuda-12/targets/x86_64-linux/lib` 加载；其他站点经核实后使用 `--dtk-cuda-lib-dir`。模块缺失先 `module avail`，再指定对应模块/路径。不要直接加载其他项目含凭据的构建脚本。

# cluster_execution

源构建为单节点单 DCU，需包 `env.sh`、匹配站点 MPI/DTK 和 CUDA 兼容库。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `bwa-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app bwa --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app bwa --dcus 1 --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/` 或 `--case-dir`。

## artifacts_to_inspect

查看本次 `bwa-verify.sam`、`bwa-verify.log`；需要性能记录时再查 `bwa-verify-time.txt`。

## completion_checks

确认 SAM 非空且有预期的比对记录，参考名称与本次输入一致，日志无致命错误；不能只见 SAM 表头就报任务完成。

单 DCU 作业结束后核对本次 `sacct` 终态与退出码、Slurm 日志、SAM 非空且具有预期记录，并检查错误日志；提交成功不是比对验证通过。

# troubleshooting

遇到索引缺失先核对文件名和参考配套；对读长不一致的 FASTQ 重新评估模式是否适用。动态库加载失败时再查 DTK CUDA 兼容目录。

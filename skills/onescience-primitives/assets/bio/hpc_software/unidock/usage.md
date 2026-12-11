# prepare_inputs

默认复制 `examples/1a30_SDF/` 的 `1a30_protein.pdbqt` 和 `1a30_ligand.sdf` 到独立目录。`--case-dir` 仍要求这两个文件名，且不会调整硬编码的示例搜索盒；其它受体任务须另选原生参数与执行路线。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，从授权渠道取得对应版本的精确地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载地址变量由授权渠道提供。

包获取遵循 [共用准备规则](#package_preparation)：优先复用已有归档或解压目录，缺失时按用户提供的精确地址下载，不覆盖已有文件。

```bash
curl -f -C - -o Uni_Dock-1.1.3.dtk2604-24Oct2026.tar.gz "$PACKAGE_URL"
```

先用 `tar -tzf` 核实实际单一顶层目录与路径安全，目标不存在时才解压。此包含 `env.sh`、`bin/unidock`、`examples/1a30_SDF/` 和更大的 `screening_test/`，默认只复制 `1a30_protein.pdbqt`、`1a30_ligand.sdf` 到包旁 `<包目录名>-verify/`；不运行带 `/tmp` 随机工作目录的原 Python 测试，避免无关 Python 环境和重复调度。加载 `sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04`、包内 `env.sh` 与 DTK CUDA 12 兼容库，预检和作业必须一致。模块布局改变需核查并显式使用 `--modulepath`、`--mpi-module`、`--dtk-module` 或 `--dtk-cuda-lib-dir`。

# launch

作业调用 `unidock`，通过 `--receptor`、`--gpu_batch`、`--dir` 和中心/尺寸参数指定任务；当前适配器使用固定盒、`--search_mode fast`、`--num_modes 1` 和固定种子。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

单 DCU 使用包内可执行文件、固定口袋坐标与种子，运行 `vina`、`fast`、`num_modes 1`。

# cluster_execution

源构建单节点单 DCU，默认 `--scoring vina`；需要核查 `vinardo` 时显式替换，但本算例的分数范围不是其它任务的校准区间。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `unidock-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app unidock --dcus 1 --scoring vina --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app unidock --dcus 1 --scoring vina --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/` 或符合原入口约定的 `--case-dir`。

## artifacts_to_inspect

检查 `unidock-verify.log` 和新 `1a30_ligand_out.sdf`，从 `Uni-Dock RESULT` 读取 `ENERGY`。

## completion_checks

本源脚本确认 SDF 非空、分数字段为数值并落在算例设定的 `-20` 至 `-1` 范围，日志无致命错误且有 `UNIDOCK_SMOKE_OK`。该范围仅用于此验证。

新的 `1a30_ligand_out.sdf` 必须非空、含 `Uni-Dock RESULT` 与有限合理能量（本包测试期望 -20 至 -1）。同时检查作业 `COMPLETED/0:0`、专用日志无致命错误且有 `UNIDOCK_SMOKE_OK`。只证明 GPU 单配体对接路径可运行，不代表结果具有药理价值。重跑由本卡运行器按旧作业号归档，不覆盖输入。

# troubleshooting

无产物时先核对文件名、分子输入和搜索区域，再查 MPI/DTK 兼容库；不要为通过测试随意移动搜索盒或更换打分函数。

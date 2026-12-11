# prepare_inputs

准备可访问的软件包和可写工作目录。适配器默认在包内 `case/` 运行；保留原例时，把 `INCAR`、`POSCAR`、`POTCAR`、`KPOINTS` 复制到独立目录并传 `--case-dir "$CASE_DIR"`。先核对结构元素与赝势顺序，续跑另核对需要的状态文件。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

仅在用户要求或压缩包缺失时于预定目录下载，不覆盖已有包：

```bash
curl -f -C - -o dcu-vasp642-25Aug2026-dtk2604-all.tar.gz "$PACKAGE_URL"
```

解压前用 `tar -tzf` 确认归档实际顶层目录，拒绝绝对路径、`..` 或异常布局。仅在目标目录不存在时从压缩包所在目录执行 `tar -xzf`；解压目录与压缩包同级，使用实际顶层目录的绝对路径作为 `PACKAGE_DIR`。不要仅凭压缩包名推断目录。

默认算例为 `PACKAGE_DIR/case`，也可通过 `--case-dir /绝对路径/算例` 指定。要求 `INCAR`、`POSCAR`、`POTCAR`、`KPOINTS` 和 `env.sh`、`bin/vasp_std`；指定 `--executable vasp_gam` 或 `vasp_ncl` 时检查对应文件。不要修改用户算例或包内旧 `vasp.slurm` 来强行获得通过结果。需调整参数时说明原因并创建独立验证副本。

# launch

作业在算例目录通过 `srun` 运行包内 `bin/vasp_std`，由程序读取当前目录输入。`--executable vasp_gam` 或 `--executable vasp_ncl` 只在输入与该构建匹配时使用。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

适配器默认使用 `module use /work2/share/sghpc_sdk/modulefiles/`、`sghpc-mpi/26.10-gcc`、`compiler/intel/2021.3.0` 和 `mpi/intelmpi/2021.3.0`，再加载包内 `env.sh`。模块不匹配时检查 `module avail` 与 `ldd`，通过 `--modulepath`、`--mpi-module`、`--intel-module`、`--intelmpi-module` 显式指定经确认的替代环境。单节点脚本使用 `I_MPI_FABRICS=shm` 与 `HSA_FORCE_FINE_GRAIN_PCIE=1`；后者在一个包内算例中与成功进入主循环相关，但不是普适结论。Slurm 分配的 DCU 设备可见性以实际环境为准。

单 DCU 或多 DCU 用 `--dcus N`；多 DCU 每 MPI 进程绑定一个 DCU。依赖非空 `WAVECAR`、`CHGCAR` 的重启算例要注意它们在重跑时会被归档。

# cluster_execution

以下以单 DCU 为例。同一节点请求多个 DCU 时调整 `--dcus`，源适配器每个 MPI 进程绑定一个 DCU，并使用包的 Intel MPI 兼容环境。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `vasp-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app vasp --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app vasp --dcus 1 --partition "$PARTITION" --submit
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

本次 `Case and work directory`，即默认包内 `case/` 或显式 `--case-dir`。

## artifacts_to_inspect

查本次 `OUTCAR`，必要时对照 `OSZICAR`；只有输入设置要求时才查 `CONTCAR`、`WAVECAR`、`CHGCAR`。

## completion_checks

核对实际执行达到预期的电子或离子阶段，检查最终收敛与致命错误；仅有早期迭代或非空 `OUTCAR` 不算完成。

用 `squeue`、`sacct`、`slurm-作业号.out` 和 `OUTCAR` 跟踪与检查；只有终态正常、退出码 0、无 VASP 致命错误且最终结果满足用户期望，才能报告验证通过。`sbatch` 接收、HIP 初始化、FFT 规划或 `DAV` 迭代都只是中间状态。

# troubleshooting

库缺失时核对站点 MPI/编译器模块。重跑前确认本卡运行器会归档的 `WAVECAR`、`CHGCAR` 是否是必要输入；依赖旧状态时先保留副本并核对续跑设置。不要通过改科研参数来掩盖运行错误。

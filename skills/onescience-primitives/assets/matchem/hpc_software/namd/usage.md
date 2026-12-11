# prepare_inputs

默认从 `examples/apoa1/` 复制所需文件，生成 `namd-verify.namd`，设置 10 步和 `outputname namd-verify`；不执行会写共享目录的原始配置。自有目录用 `--case-dir`，必要时 `--config` 指定目录内文件名；最后生效的 `outputname` 仍需为 `namd-verify`。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

下载来源与同级解压遵循 [共用包准备规则](#package_preparation)：

```bash
curl -f -C - -o NAMD-2.15a1.dtk2604-09Apr2026.tar.gz "$PACKAGE_URL"
```

包的可执行文件是根目录 `namd2`，没有 `env.sh`。默认从 `examples/apoa1/` 复制 `.pdb`、`.psf`、两个参数文件到包旁 `<包目录名>-verify/`，将原 `apoa1.namd` 复制成独立 `namd-verify.namd`，在末尾覆盖为 `numsteps 10` 和 `outputname namd-verify`。原配置写 `/usr/tmp/apoa1-out`，绝不可直接运行而污染共享目录；生成的验证配置不可覆盖已有不同内容。自有配置需将最后的 `outputname` 定为 `namd-verify`，并核实配置没有其他写出共享路径或依赖旧输出的指令。

# launch

作业内 `mpirun -np 1` 启动包根目录 `namd2` 和目标配置；适配器设置 `++ppn`、亲和性和 `+devices 0`，这里 `0` 指 Slurm 作业内可见设备。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认加载 `module use /work2/share/sghpc_sdk/modulefiles/`、`mpi/openmpi/openmpi-4.0.5-gcc7.3.1` 和 `compiler/dtk/26.04`；当前站点使用 `sghpc-mpi/26.10-gcc` 时缺少 `libopen-pal.so.40`、`libopen-rte.so.40`，改用前者后登录节点动态库预检通过，**尚未证明计算节点运行兼容**。包内 `namd2_run.sh` 使用旧站点路径、`module purge` 及旧 ROCm 模块，**不要直接 source**；现场模块不符时先用 `module avail` 查找，明确传 `--modulepath`、`--mpi-module`、`--dtk-module` 并重新预检。

可参考站点维护方提供的单进程 `mpirun`、`++ppn`、CPU 亲和性及 `+devices 0` 启动方式；该脚本属于**另一份构建**，其 4 DCU 资源请求、固定 `HIP_VISIBLE_DEVICES=2`、绝对程序路径及未确认的 DTK/代理环境均不照搬。当前适配器保持单节点单 DCU、`--cpus-per-task` 随分区计算，`mpirun -np 1` 并取 `++ppn=max(1, CPU数-1)`，预检同时确认 `mpirun` 可用。修改后的脚本默认命名 `namd-verify-mpi.slurm`，已有 `namd-verify.slurm` 不覆盖。作业由 Slurm 限定资源，不手工指定物理 DCU 编号；不推断多节点或多 DCU 的 Charm++ 配置。

# cluster_execution

当前路线单节点、单 DCU。需要与该 NAMD 构建 ABI 匹配的 OpenMPI 和 DTK；不要用另一构建或历史脚本的设备号。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `namd-verify-mpi.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app namd --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app namd --dcus 1 --partition "$PARTITION" --submit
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

首先读 `namd-verify.log`；按配置核对 `namd-verify.*` 的轨迹、坐标、速度和盒状态。

## completion_checks

检查本次日志到达配置的步数、正常结束、无致命错误；默认验证为 10 步，并核对该配置实际应写出的新产物。

提交后检查本次 Slurm 终态、退出码、`namd-verify.log` 的正常结束标志和实际输出；错误或未完工不能报告验证通过。

# troubleshooting

若找不到 `libopen-pal.so.40` 等库，检查站点 MPI 与包 ABI。重试前检查配置中所有输出路径及旧状态引用，避免污染共享目录。

# prepare_inputs

默认读取 `examples/benchBNC/benchBNC.tpr`，默认工作目录也是该目录且须可写。不希望写入软件包时，将 TPR 复制到独立可写目录，以 `--case-dir "$CASE_DIR"` 指定；有多个 TPR 时用 `--tpr "$TPR"` 传该目录内的文件名。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

仅当压缩包缺失或用户要求重新下载时下载，分别保存和解压，不覆盖已存在目录：

```bash
curl -f -C - -o Gromacs-v2024.1.dtk2604-17Apr2026.tar.gz "$GROMACS_SERIAL_PACKAGE_URL"
curl -f -C - -o Gromacs-v2024.1_mpi.dtk2604-17Apr2026.tar.gz "$GROMACS_MPI_PACKAGE_URL"
```

压缩包和解压目录位于同一上级目录。解压前用 `tar -tzf` 检查顶层目录与路径，拒绝绝对路径、`..` 和意外布局；仅在目标不存在时运行 `tar -xzf`。单进程包包含 `bin/gmx`，MPI 包包含 `bin/gmx_mpi`，各自都带 `env.sh` 和 `examples/benchBNC/benchBNC.tpr`；别把一个包用于另一变体。自有算例目录需包含 `.tpr`；超过一个时通过 `--tpr` 明确指定输入文件。不必解压 `benchBNC.zip`。

# launch

计算节点调用 `gmx mdrun -s <tpr> -deffnm gromacs-verify -nb gpu` 或 MPI 构建的 `gmx_mpi mdrun`。单进程加 `-ntmpi 1`；MPI 版由适配器使用 `srun --mpi=pmix`，多 DCU 路线每进程绑定一个 DCU。线程数由站点分配决定。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认使用 `module use /work2/share/sghpc_sdk/modulefiles/`、`sghpc-mpi/26.10-gcc` 和 `compiler/dtk/26.04`，随后加载**所选软件包**的 `env.sh`。包内二进制依赖 `libcudart.so.12` 和 `libcufft.so.11` 等 DTK 兼容库，库目录从模块的 `DTKROOT` 推导；不同站点先检查 `module avail`、`ldd`，必要时显式指定 `--modulepath`、`--mpi-module`、`--dtk-module` 或 `--dtk-cuda-lib-dir`。可向维护方核对站点模块配置，但不能直接加载站点编译脚本：它清空模块、设置含凭据的代理并开启命令跟踪。不要记录或传播其凭据。

单进程版调用 `gmx mdrun -s 输入.tpr -deffnm gromacs-verify -nb gpu -ntmpi 1`；MPI 版调用 `gmx_mpi mdrun` 并用 `srun --mpi=pmix` 每 DCU 启动一个进程。本卡运行器根据分区计算 `-ntomp`，多 DCU 绑定每进程一个 DCU。真实包在当前登录节点已通过动态库预检与 `--version` 检查；这不证明目标计算节点的 GPU 加速运行可用。适配器只将 `gromacs-verify` 命名的计算输出及旧 Slurm 日志归档，不移动 `.tpr`、`.zip` 或提交脚本。

# cluster_execution

选择与变体匹配的 GROMACS 2024.1 包。以下使用含 `bin/gmx` 的单进程包；MPI 路线须换含 `bin/gmx_mpi` 的独立包、把 `--variant serial` 改为 `--variant mpi`，并按已确认的单节点资源修改 `--dcus`。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `gromacs-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app gromacs --variant serial --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app gromacs --variant serial --dcus 1 --partition "$PARTITION" --submit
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

包内 `examples/benchBNC/` 或 `--case-dir`，由提交回显确认。

## artifacts_to_inspect

查看 `gromacs-verify.log`，以及该 TPR 实际启用的能量、轨迹、结构和 checkpoint 输出。

## completion_checks

确认 `mdrun` 达到算例指定的结束步数或已约定的终止条件，无致命错误，并核对本次应生成的文件。不用旧轨迹或仅 `COMPLETED` 代替应用证据。

作业结束后结合 `sacct`、`slurm-作业号.out`、`gromacs-verify.log` 和实际结果判断是否正常完成；退出码非 0、日志有致命错误或未得到预期结果均不能宣称验证通过。

# troubleshooting

先区分选错包与 TPR 文件歧义，再排查 MPI/DTK 兼容库。本卡运行器仅归档 `gromacs-verify` 前缀的约定输出；正式续跑先保留所需 `.cpt`，不要不加区分地重提。

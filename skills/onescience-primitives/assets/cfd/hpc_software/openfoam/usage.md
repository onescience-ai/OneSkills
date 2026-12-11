# prepare_inputs

默认从 `examples/cavity` 复制 `0/{U,p}`、物性及 `system/` 求解字典到包旁独立目录，不复制旧网格、时间目录或日志。自有 `--case-dir` 必须符合 `icoFoam` 输入结构；源脚本固定检查 `0.05`，不同终止时间需要单独的可执行路线与验收。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，从授权渠道取得对应版本的精确地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载地址变量由授权渠道提供。

按[共用包准备规则](#package_preparation)优先复用已可访问的归档或解压目录。源技能记录的 `AMBER-v24.dtk2604-13Nov2026.tar.gz` 下载命令属于 **AMBER**，不可作为 OpenFOAM 下载源；源站点已有 `OpenFOAM-v2.2.dtk2604-15Nov2026.tar.gz` 及同名解压目录。若本地缺失，先获取经确认的正确 OpenFOAM 下载地址，不猜测或复用 AMBER 链接。包内实际布局为 `env.sh`、`OpenFOAM-v2112-Opt/` 和 `examples/cavity/`，不从归档名推断内部应用版本。

# launch

作业先执行 `blockMesh -case "$PWD"`；确认生成网格后执行 `icoFoam -case "$PWD"`，两步各有日志。适配器核对二进制来自目标包。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认 cavity 是 20x20x1 网格、10 步至 `0.05` 时刻。仅复制 `0/{U,p}`、`constant/transportProperties`、`system/{blockMeshDict,controlDict,fvSchemes,fvSolution}` 到包旁独立目录，不复制已有网格、时间步或日志。先运行 `blockMesh`、再运行 `icoFoam`；本包的 `env.sh` source `OpenFOAM-v2112-Opt/etc/bashrc`，其初始化脚本不能在 nounset 下直接运行。预检与作业用相同模块加载，再通过条件块 source 环境，加载后恢复 nounset；**不要在生成脚本写 `set +e`**，也不要直接使用包内 `cavity3D/M/openfoam-cavity-run.sh` 中的硬编码个人路径和设备号。

# cluster_execution

源包使用 `OpenFOAM-v2112-Opt` 下的 HIP 构建；本卡运行器为当前入口申请单节点单 DCU。仅提交该算例不能证明求解内核使用了 DCU。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `openfoam-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app openfoam --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app openfoam --dcus 1 --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/` 或 `--case-dir`；网格在 `constant/polyMesh/`，场在该验证的 `0.05/`。

## artifacts_to_inspect

查看 `openfoam-verify.blockMesh.log`、`openfoam-verify.icoFoam.log`、`constant/polyMesh/points` 和 `0.05/{U,p}`。

## completion_checks

两段日志均有独立 `End`，求解日志到 `Time = 0.05`，无 `FOAM FATAL` 等错误，网格及场文件为本次生成且非空，并核对 `OPENFOAM_SMOKE_OK`。

验收要求本次 `constant/polyMesh/points`、`0.05/{U,p}` 非空，两段日志均包含独立 `End` 行且求解日志到达 `Time = 0.05`，无 `FOAM FATAL` 等致命错误；同时核对 Slurm `COMPLETED/0:0` 和 `OPENFOAM_SMOKE_OK`。数字时间目录和专用日志交由本卡运行器归档；旧网格位于 `constant/` 输入树内，本卡运行器的重跑快照会先将它复制到 `run_旧作业号/` 再重新网格化。此用例验证网格工具与求解器可用，并不单独证明 GPU 内核确实参与运算。

# troubleshooting

先判断错误在网格生成还是求解，然后查边界名称、初值和离散字典。环境初始化失败时按本页运行环境说明加载本包，不执行带固定设备号的历史脚本；重跑不要沿用旧网格当证据。

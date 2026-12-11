# prepare_inputs

默认将 `examples/seek_kpath/GaAs_bulk/POSCAR` 复制到包旁专用目录。自有 `POSCAR` 放在独立 `--case-dir`；不要混入研究任务已有的 `INCAR`、`POTCAR` 或未识别的历史输出。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

获取遵循 [共用包准备规则](#package_preparation)，已有归档或解压目录优先复用。缺失时使用：

```bash
curl -f -C - -o vaspkit-v1.5.1.dtk2604-24Nov2026.tar.gz "$PACKAGE_URL"
```

按实际归档清单校验安全与顶层目录后解压，不从归档名推断软件目录。包内应含 `bin/vaspkit`、`env.sh`、`how_to_set_environment_variables`、`utilities/`、`potpaw54/` 和 `examples/seek_kpath/GaAs_bulk/POSCAR`。不要执行 `setup.sh`，它会改 `~/.bashrc` 和 `~/.vaspkit`。适配器只复制 826 字节的 POSCAR 到包旁 `<实际包目录名>-verify/`；任务 303 不运行 VASP，也无需复制参考输出。`env.sh` 按包位置设置 PATH；运行时创建临时 HOME，并基于包内模板生成 `.vaspkit`，进程退出即清理。LDA/PBE/GGA 路径优先检查 `$PWD/potpaw54/{potpaw,potpaw_PBE64,potpaw_GGA}`，否则使用 `$PACKAGE_DIR/potpaw54/` 下相应目录；有不同布局可用绝对路径环境变量 `VASP_LDA_PATH`、`VASP_PBE_PATH`、`VASP_GGA_PATH` 覆盖。因 VASPKIT 读取较长赝势路径时可能截断，配置里使用临时 HOME 下指向实际位置的短软链接；utilities 同理。模板中的 `.FASLE.`/`.FLASE.` 在临时配置里修正为 `.FALSE.`，不修改原包。

# launch

作业在工作目录调用 `vaspkit -task 303 -symprec 1e-5`。源适配器建立临时 `HOME` 和 `.vaspkit`，不调用会修改用户配置的 `setup.sh`。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

在 `--case-dir` 指定目录时必须使用专用算例工作目录，不得带已有 INCAR/POTCAR 或结果（除非已有 Slurm 作业日志可识别旧结果）。其 `POSCAR` 是输入，`KPATH.in`、`PRIMCELL.vasp`、`HIGH_SYMMETRY_POINTS`、`SYMMETRY`、`INCAR`、`POTCAR` 为此任务输出，会在重跑时按本卡的重跑规则归档。

# cluster_execution

任务实际使用 CPU；本卡运行器仍要求在单节点 DCU 分区申请一个 DCU，这不是 VASPKIT 的硬件需求。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `vaspkit-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app vaspkit --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app vaspkit --dcus 1 --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/` 或显式 `--case-dir`。

## artifacts_to_inspect

检查 `vaspkit-verify.log`、`KPATH.in`、`PRIMCELL.vasp`、`HIGH_SYMMETRY_POINTS` 和当前任务的 `POTCAR`。

## completion_checks

确认目标文件来自本次生成且非空，日志无错误并出现 `VASPKIT_SMOKE_OK`；不把文件存在解释成能带求解成功。

作业末尾要求 k 路径、原胞和 POTCAR 非空，日志不得包含错误标志，Slurm 日志含 `VASPKIT_SMOKE_OK`，`sacct` 显示 `COMPLETED`、退出码 `0:0`；不应把包内预置的参考结果当作本次运行证据。若无可用 DCU 分区，报告本卡运行器的资源限制，不把 CPU-only 工具伪称必须使用 DCU。此验证只证明轻量结构/k 路径功能可运行，不证明 VASP 本体或所有 VASPKIT 模块可用。

# troubleshooting

缺赝势目录时核对 `VASP_LDA_PATH`、`VASP_PBE_PATH`、`VASP_GGA_PATH`，不要混用或分发非授权赝势。路径或对称性异常时先检查结构与容差。

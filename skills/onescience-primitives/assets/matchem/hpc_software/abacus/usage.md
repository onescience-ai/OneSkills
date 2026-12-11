# prepare_inputs

选 PW 或 LCAO。默认分别准备 `examples/si16_pw/` 和 `examples/lcao_Si2/`；有自有算例时同时指定 `--basis` 与独立 `--case-dir`。源适配器仍检查其要求的硅赝势/轨道文件，通用非硅算例不要当成当前入口已支持。LCAO 资源缺失时见下方依赖准备说明。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

包准备按 [共用规则](#package_preparation) 优先复用归档/已解压目录。缺失时下载：

```bash
curl -f -C - -o Abacus-3.9.0.27.dtk26.04-04Nov2026.tar.gz "$PACKAGE_URL"
```

校验归档仅有安全相对路径和单一实际顶层目录后解压；不从归档名推断目录，不覆盖旧包。此包有 `bin/abacus_2g`、`env.sh`、`examples/si16_pw/` 和 `examples/lcao_Si2/`。`bin/abacus` 是包内相对软链接，提交直接使用真实二进制 `abacus_2g`。每模式只复制算例必要输入到包旁 `<实际包目录名>-verify/{pw,lcao}/`，不复制 `OUT.autotest/` 参考结果；重跑交由本卡运行器归档。

PW 算例将 `INPUT`、`STRU`、`KPT` 和 `Si_ONCV_PBE-1.0.upf` 分别暂存到工作目录与 `PP_ORB/`，维持原始 `STRU` 的相对赝势引用。LCAO 算例缺少 `Si.pz-vbc.UPF`、`Si_lda_8.0au_50Ry_2s2p1d` 两个上游测试数据，且 `INPUT` 引用不存在的 `../../../tests/PP_ORB`；工作目录内修改这两行指向本次 `PP_ORB/`，源包保持不变。运行前通过 `python3 -B "$APP_DIR/scripts/prepare_dependencies.py" "$PACKAGE_DIR"` 检查现有 `--pp-orb-dir`、`ABACUS_PP_ORB_DIR`、本站 ABACUS 构建树，再检查包内 `dependencies/PP_ORB`；全缺失时从官方 [deepmodeling/abacus-develop](https://github.com/deepmodeling/abacus-develop/tree/v3.9.0.27/tests/PP_ORB) 的 `v3.9.0.27/tests/PP_ORB` 下载至包内并校验文件 SHA-256。只验证 PW 时传 `--basis pw`，不获取不需要的 LCAO 数据。自定义来源使用 `--pp-orb-dir` 并验证文件内容/许可，不静默覆盖已有文件。适配器本身不联网，只有准备器负责获取。

# launch

两路线均在各自工作目录用 `srun` 调包内 `bin/abacus_2g`，由 `INPUT` 决定基组；不同路线不能共用同一个结果目录。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

运行时使用 `sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04`、包内 `env.sh` 和 DTK CUDA 12 兼容库；FFTW 和 OpenBLAS 优先由相同运行环境解析，若没有则选择已安装的可信库目录并用 `--fftw-lib-dir`/`--openblas-lib-dir` 显式传入，预检和作业必须加载一致。确实无可用版本时，在加载站点模块后执行准备器 `--build-missing-libs`：它从 FFTW 官方 3.3.10、OpenBLAS 官方 v0.3.21 下载固定源归档，核对 SHA-256 并在包内 `dependencies/` 编译，确认所需 SONAME；适配器仅在环境中解析不到对应库时自动加载包内构建产物。准备器不会尝试替换 MPI、DTK、GPU 驱动或编译器 ABI，构建失败、版本不兼容时报告阻断而非提交作业。包目录需可写，且编译工具和站点运行时须可用。

# cluster_execution

每个作业仅单 DCU。以下命令只验证 PW；改成 `--basis lcao` 只测 LCAO，省略 `--basis` 时包装器分别执行两次，每次对应独立作业和目录。自有算例或指定旧作业号时不能省略基组。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

验证 LCAO 前先核对赝势和轨道。若需准备缺失依赖，单独运行 `python3 -B "$APP_DIR/scripts/prepare_dependencies.py" "$PACKAGE_DIR" --basis lcao`；这一步可能联网并写入软件包，`--build-missing-libs` 还会编译库，应先确认授权和写权限。

在登录节点仅预检并生成或复用 `abacus-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/verify.py" "$PACKAGE_DIR" --basis pw --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/verify.py" "$PACKAGE_DIR" --basis pw --dcus 1 --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/pw/` 或 `<包目录名>-verify/lcao/`，也可为显式提供的独立目录。

## artifacts_to_inspect

默认 PW 查看 `OUT.autotest/running_scf.log`，LCAO 查看 `OUT.ABACUS/running_scf.log`；同时读各自的 `abacus-verify.log`。

## completion_checks

逐分支确认本次日志有 `#SCF IS CONVERGED#`、`E_KohnSham` 与 `Total  Time  :`，无致命错误，并核对相应 `ABACUS_PW_SMOKE_OK` 或 `ABACUS_LCAO_SMOKE_OK`；任一未通过就不报双路线通过。

PW 输出 `OUT.autotest/running_scf.log`，LCAO 输出 `OUT.ABACUS/running_scf.log`；逐个确认本次日志存在、包含 `#SCF IS CONVERGED#`、`E_KohnSham` 与结束行 `Total  Time  :`，同时 `sacct` 为 `COMPLETED/0:0`、Slurm 日志含对应 `ABACUS_PW_SMOKE_OK` 或 `ABACUS_LCAO_SMOKE_OK`。预检 `ldd` 仅证明链接库就绪，不能替代计算。使用两个独立作业时分别记录结果，不混用旧输出。

# troubleshooting

区分缺数值轨道、赝势引用不正确与动态库缺失；不要用 PW 代替用户要求的 LCAO。库或路径调整后重新预检，持续 SCF 不收敛则交回方法设置。

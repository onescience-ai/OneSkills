# prepare_inputs

适配器把包内 `example/gb_ala3` 的三个 `benchmark.*` 输入放入包旁目录；`--case-dir` 可指定含相同文件名的专用目录。当前验收固定要求 20 步，其他任务需另定义验收。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

已有归档或解压目录优先复用，按 [共用包准备规则](#package_preparation) 核查路径和链接。缺失时使用：

```bash
curl -f -C - -o AMBER-v24.dtk2604-13Nov2026.tar.gz "$PACKAGE_URL"
```

校验归档真实顶层目录后解压。此包包含三个指向构建机绝对路径的链接（`bin/pmemd.hip`、`bin/pmemd.hip.MPI`、`dat/leap/cmd/leaprc.protein.ff12pol`），不可依赖这些链接运行或认为包完全可搬迁。首次解压时用 `tar -xzf` 的三个精确 `--exclude` 排除这些条目，其他内容保持原样；若已有解压目录则不覆盖。验证始终使用包内真实文件 `bin/pmemd.hip_SPFP`；不覆盖、不重定向外部目标。`amber.sh` 在源文件时依照其自身位置计算 `AMBERHOME`，预检和批作业均通过本卡运行器传入的 `AMBER_PACKAGE_DIR` 加载，避免固定安装路径；无需直接加载包内 `scripts/env.sh`，其中有 `module purge`。已知此二进制依赖 MPI/DTK CUDA 兼容库；先加载站点 `sghpc-mpi/26.10-gcc` 与 `compiler/dtk/26.04`，并使用 DTK 的 CUDA 12 兼容目录。站点布局变化时核实后通过适配器参数覆盖，不能静默跳过动态库预检。不要直接 `sbatch` 自动生成的脚本，包路径需由本卡运行器传入。

默认最小算例 `example/gb_ala3` 含 42 原子、20 步；仅复制 `benchmark.in`、`benchmark.top`、`benchmark.rst` 到包旁 `<实际包目录名>-verify/`，不复制旧 `mdout`、`smoke.*`。在专用工作目录使用 1 个 DCU 运行 `pmemd.hip_SPFP`。批作业检查新的 `amber-verify.mdout`、`amber-verify.rst` 非空，`NSTEP = 20`、`Final Performance Info` 且无错误标志，并输出 `AMBER_SMOKE_OK`；最终由技能核对 `sacct` 的 `COMPLETED/0:0` 与本次日志。重跑由本卡运行器按作业号归档，源输入不覆盖。`--case-dir` 必须为专用工作目录，避免本技能的结果名与已有文件冲突。

### Python 隔离（仅 AmberTools Python 工作流）

`pmemd.hip_SPFP` 的默认冒烟不调用 Python，因此不为它创建环境。若用户要用 AmberTools Python 命令或 Python 算例，按独立环境准备：先核对已有专用 Python 3.10 环境与包内 `lib/python3.10/site-packages`，可安全复用则复用；否则用 Conda 创建 `AMBER_v24_ENV_python3.10`，无 Conda 时用 Python 3.10 `venv` 在可写环境目录创建同名环境。禁止向共享 base/系统 Python 安装或覆盖已有同名环境，依赖不足则明确报告，不从公网静默安装另一版本 AMBER。只在已核实环境中显式安装/配置确需的包，并用环境的绝对解释器传 `--python` 预检版本及 `parmed` 的来源。`amber.sh` 会将 AMBER 自带 Python 模块路径加入 `PYTHONPATH`，所以仅此项配置不证明 Python 已隔离；计算脚本及预检必须使用同一解释器。若另需 Python 驱动的生产算例，应单独定义输入、运行命令与结果判据，不把本 GPU 冒烟当作它的验证。

# launch

作业调用 `pmemd.hip_SPFP -O -i benchmark.in -p benchmark.top -c benchmark.rst -o amber-verify.mdout -r amber-verify.rst -x amber-verify.mdcrd`。这里的 `-O` 允许覆盖指定输出，必须使用专用目录。

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

# cluster_execution

单节点单 DCU，使用包内真实 `bin/pmemd.hip_SPFP`。默认 PMEMD 不用 Python；仅需额外核对 AmberTools 时按本页 Python 隔离说明提供独立解释器和 `--python`。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `amber-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app amber --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app amber --dcus 1 --partition "$PARTITION" --submit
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

查看 `amber-verify.mdout`、`amber-verify.rst` 和 `amber-verify.log`；配置启用轨迹时才检查 `.mdcrd`。

## completion_checks

默认算例检查 `NSTEP = 20`、`Final Performance Info`、新重启文件非空、无致命错误，以及 `AMBER_SMOKE_OK`。

# troubleshooting

依赖报错时先区分包内外部软链接与 MPI/DTK 库问题。不要直接执行会清空模块的旧站点脚本；续跑先保留所需状态。

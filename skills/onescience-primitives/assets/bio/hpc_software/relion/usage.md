# prepare_inputs

默认暂存 `examples/Select/job009/class_averages.mrcs` 到包旁独立目录。自有图像放入 `--case-dir` 后用 `--image` 指定 `.mrc` 或 `.mrcs` 文件名。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，从授权渠道取得对应版本的精确地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载地址变量由授权渠道提供。

下载来源与同级解压遵循 [共用包准备规则](#package_preparation)：

```bash
curl -f -C - -o RELION-v5.0.dtk2604-17Apr2026.tar.gz "$PACKAGE_URL"
```

包内提供 `env.sh`、`bin/relion_image_handler` 和 `examples/Select/job009/class_averages.mrcs`（小型已有图像）。默认复制到包旁 `<包目录名>-verify/`，执行 `relion_image_handler --i ... --o relion-verify.mrcs --multiply_constant 1`，不覆盖源文件；自有图像用 `--case-dir`、`--image`。这是 **CPU 图像处理冒烟测试**，即使在 DCU 分区运行也不能证明 GPU 精修、重构、MotionCorr 或 Python 扩展可用；缺少完整 GPU 算例时须向用户说明验证范围。RELION 的可选 Python 模块也不因为此测试而自动安装 PyTorch。

# launch

在计算节点运行 `relion_image_handler --i <图像文件> --o relion-verify.mrcs --multiply_constant 1`，不覆盖输入。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认 `module use /work2/share/sghpc_sdk/modulefiles/`、`module load sghpc-mpi/26.10-gcc`，随后 source 包内 `env.sh`；不符时 `module avail` 并明确选择模块。`--check` 只检查模块与库。

# cluster_execution

需要包的 `env.sh` 和匹配的 MPI 模块。示例实际用 CPU；单节点、单 DCU 的申请来自当前本卡运行器约束，不是图像操作的硬件需求。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `relion-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app relion --dcus 1 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app relion --dcus 1 --partition "$PARTITION" --submit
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

查看 `relion-verify.log` 和本次生成的 `relion-verify.mrcs`，与源图像区分。

## completion_checks

检查新图像文件非空、日志无致命错误且作业正常结束；需要使用图像结果时进一步检查栈是否可读、结构是否符合预期。

授权提交后检查本次 `sacct` 终态、退出码、`slurm-作业号.out`、`relion-verify.log`，并确认新的 `relion-verify.mrcs` 非空；不得用包内现有图像或历史日志代替本次运行结果。

# troubleshooting

优先检查输入扩展名、实际文件结构和包可执行文件；模块不符时只替换为核实的站点模块。不要为当前测试加装无关 PyTorch。

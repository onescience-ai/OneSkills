# prepare_inputs

准备 `examples/water/se_e2_a/input_torch.json` 和 `examples/water/data/data_0`，默认由适配器暂存并派生 `smoke.json`。自有 `--case-dir` 仍须满足适配器规定的目录与文件布局，且会被限制为两步，不是生产训练入口。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

复用已存在的 `deepmdkit-v3.2.0.dtk2604-17Nov2026.tar.gz`；否则遵循[共用准备规则](#package_preparation)，从用户提供的地址下载且不覆盖已有文件：

```bash
curl -f -C - -o deepmdkit-v3.2.0.dtk2604-17Nov2026.tar.gz "$PACKAGE_URL"
```

解压前检查 `tar -tzf` 的单一顶层目录及路径安全；目录不存在时才解压。此包无 `env.sh`，包含 `dist/deepmd_kit-3.2.1.dev38+gd9decb7f9.d20261116-py37-none-linux_x86_64.whl`、`examples/water/se_e2_a/input_torch.json` 和 `examples/water/data/data_0`。仅在包旁独立目录复制水训练输入和一组数据，包内数据不可写。按 JSON 结构把训练/验证系统指向暂存数据，将步数和曲线/存档频率设为两步/每步，生成 `smoke.json`，不修改原输入。此包的 `examples/water/dpa2/frozen_model.pth` 与当前 wheel 推理签名不匹配，不用它作为验收依据。

使用独立 Python 环境：先核对既有项目环境，安装依赖可能影响共享环境时新建独立 Conda/venv，不修改 base、系统 Python 或其他任务环境。命名建议 `DEEPMDKIT_v3.2.0_ENV_python3.10`。先核对目标 Python 的 ABI、包内 wheel METADATA、pip 解析计划和 DAS Torch 的实际版本，缺少依赖时查已授权的离线源/镜像；不得用公共 PyPI 的 CPU/CUDA Torch 替换 DAS 版。使用目标解释器的绝对路径安装**此包内 wheel**，运行 `python -m pip check`，确认导入文件在独立环境内且与包内 wheel 一致。已有隔离环境满足这些核对时直接复用。

# launch

计算节点先进行 PyTorch 加速器张量自检，然后以 `DP_BACKEND=pytorch` 用目标解释器执行 `python -m deepmd train smoke.json`。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

本卡 [DAS 配置](spec.md#das_profile)仅摘录 `das-frameworks` 的 PyTorch/Triton DTK2604 明确配对、`dcc/gcvm/lib` 动态库路径和站点模块。选择实际 DTK 与 Python ABI 后用 Python 包元数据完整版本校验 Torch/Triton 配对，再测试 `torch.version.hip` 和 Triton runtime；`torch.__version__` 有时不包含 DAS 后缀。现有资料是候选匹配而非任意版本兼容保证。来源规则见站点 `das-frameworks` 的 `pytorch.md`、`triton.md` 和 `selection.md`，不要直接照搬其他 DTK 的规则或未验证下载链接。

# cluster_execution

单节点单 DCU；使用 `APP_PYTHON` 指向绝对隔离解释器，安装包内 wheel 并核对 DAS Torch/Triton、Python ABI、HIP 和 DTK，不用通用 Torch 代替站点构建。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

保留本卡资产 `references/das_profiles.json`，否则 `--das-profile dtk2604` 无法解析。

在登录节点仅预检并生成或复用 `deepmdkit-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app deepmdkit --dcus 1 --python "$APP_PYTHON" --das-profile dtk2604 --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app deepmdkit --dcus 1 --python "$APP_PYTHON" --das-profile dtk2604 --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/` 或按适配器布局准备的独立 `--case-dir`。

## artifacts_to_inspect

查看 `deepmdkit-verify.log`、`lcurve.out` 和 `model.ckpt.pt`；Slurm 日志记录本次标记。

## completion_checks

确认 `DEEPMDKIT_DCU_OK`、`DEEPMDKIT_SMOKE_OK` 与两步训练的本次非空曲线和 checkpoint 同时出现；不能根据预检成功或已有旧模型报通过。

单 DCU 作业强制进行 Torch GPU 张量运算，再在 `DP_BACKEND=pytorch` 下运行包内水体系两步 `dp train smoke.json`。提交后核验 `sacct` 状态与退出码、新生成的训练曲线及 checkpoint、`DEEPMDKIT_DCU_OK` 和 `DEEPMDKIT_SMOKE_OK`。成功只证明短程 GPU 训练链路可用，不代表模型达到科学精度。

# troubleshooting

导入或 HIP 自检失败时确认实际解释器、导入来源、DAS 配对和动态库；训练失败时检查系统路径、标签和输入格式，不隐式切换到 CPU。

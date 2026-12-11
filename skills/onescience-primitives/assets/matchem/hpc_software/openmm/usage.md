# prepare_inputs

选择与包内 wheel 相符的独立 Python 3.10，确认版本、导入来源和 HIP。默认以 `examples/HelloArgon.cpp` 为参考由适配器构造 Python 示例；自有 `.py` 放入 `--case-dir`，加 `--input-script` 指定文件名。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。通用安全解压和代理规则见 [本卡包准备说明](#package_preparation)。

仅在压缩包不存在或用户要求重新下载时获取，不覆盖已有文件。需要代理时，从执行环境安全提供 `DCU_DOWNLOAD_PROXY`，在子 shell 中临时设置三种代理；不把代理地址或凭据写入技能、脚本、日志或 Conda 配置。子 shell 退出即恢复此前的代理变量，任务结束后在原 shell 中清除不再需要的 `DCU_DOWNLOAD_PROXY`。代理失效时重新获取当前值，不能固化旧值：

```bash
(
  if [ -n "${DCU_DOWNLOAD_PROXY:-}" ]; then
    export http_proxy="$DCU_DOWNLOAD_PROXY"
    export https_proxy="$DCU_DOWNLOAD_PROXY"
    export ftp_proxy="$DCU_DOWNLOAD_PROXY"
  fi
  curl -f -C - -o OpenMM-v8.3.1.dtk2604-23Nov2026.tar.gz "$PACKAGE_URL"
)
```

先用 `tar -tzf` 检查实际顶层目录，拒绝绝对路径、`..` 和异常布局；仅当目标目录不存在时，在压缩包所在目录解压 `tar -xzf`。以解压后的真实绝对路径作为 `PACKAGE_DIR`，不从压缩包文件名推断。已检查的此版包包含 `env.sh`、`dist/openmm-8.3.1-cp310-cp310-linux_x86_64.whl`、`lib/libOpenMM.so`、`lib/plugins/libOpenMMHIP.so` 和 `examples/HelloArgon.cpp`。不同版包应先重新核实内容，当前适配器只接受此 wheel 布局。

### Python 环境和模块

先核对已有项目 Python 的解释器、版本、安装包及是否被其他任务共享。已有 Python 3.10 隔离环境满足要求且可安全使用时复用；安装/更改依赖会影响其他工作时才创建新环境。命名统一为 `应用名_v应用版本_ENV_python版本`，本版是 `OPENMM_v8.3.1_ENV_python3.10`。有 Conda 时用 `conda create -n OPENMM_v8.3.1_ENV_python3.10 python=3.10`；没有 Conda 时用 `python3.10 -m venv /可写环境根目录/OPENMM_v8.3.1_ENV_python3.10`，先确认 Python 3.10 与 venv/pip 可用。环境位置遵循项目或用户约定，不固定写在软件包内。同名环境已存在但不兼容时不得覆盖或擅自改动，应先确认其他可复用环境或与用户协商位置。不要修改共享 base、系统 Python 或 shell 全局配置。

无论默认冒烟测试还是 `--input-script` 指定算例，必须先将**这个包内**的 `dist/openmm-8.3.1-cp310-cp310-linux_x86_64.whl` 安装到选定的隔离环境，不能只依赖系统中同名包。wheel 的 METADATA 声明依赖 `numpy`；通过隔离环境的绝对解释器运行 `"/环境路径/bin/python" -m pip install "$PACKAGE_DIR/dist/openmm-8.3.1-cp310-cp310-linux_x86_64.whl"`，先核对依赖解析，避免公网普通版覆盖 DCU 版。离线环境先检查已有依赖与包源，缺依赖时报告缺项，不静默扩大网络安装范围。核对解释器的 `sys.executable`、`sys.prefix`，确认实际导入的 OpenMM 来自目标环境且版本为 8.3.1、HIP 插件可加载；安装失败不得进入脚本生成或提交。将 `--python` 设为该解释器的绝对路径。

# launch

默认作业内使用目标 Python 构造 `System`/`NonbondedForce`、`VerletIntegrator` 和 HIP `Context`，设置位置后 `step(10)`，读取势能。自有路线在作业内执行指定 `.py`，其平台由脚本决定。

## runtime_environment

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

默认执行 `module use /work2/share/sghpc_sdk/modulefiles/`、`module load sghpc-mpi/26.10-gcc`，再执行 `source "$PACKAGE_DIR/env.sh"`。找不到模块时先检查 `module avail`，核对现场可用模块后用 `--modulepath`、`--mpi-module` 明确传入替代值。可向维护方核对站点模块选择，但不要直接加载包外的历史构建脚本：这类脚本可能含代理凭据、模块重置和命令跟踪。Slurm 作业重新加载相同模块，使用传入的包绝对路径和 Python 解释器，不依赖登录 shell 中 Conda 激活状态。

# cluster_execution

运行前将包内 OpenMM wheel 安装到隔离环境，`APP_PYTHON` 指该环境的绝对解释器；单节点单 DCU。预检确认正确版本及 HIP 插件注册。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `openmm-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app openmm --dcus 1 --python "$APP_PYTHON" --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app openmm --dcus 1 --python "$APP_PYTHON" --partition "$PARTITION" --submit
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

默认包内 `examples/`（须可写），或 `--case-dir`。

## artifacts_to_inspect

默认检查 `openmm-verify.log` 中的势能和 HIP 标记；自有脚本以约定的应用产物为准。

## completion_checks

默认须出现 `OPENMM_HIP_VERIFY_OK` 和有限的势能；自有脚本不承诺打印该标记，不能仅据插件注册或 Slurm 成功就判定它使用了 HIP。

默认算例在包内 `examples/` 工作目录，参考 `HelloArgon.cpp` 的三粒子体系，以包内 wheel 的 Python API 执行十步并显式选用 `HIP`；能量须为有限值，日志须出现 `OPENMM_HIP_VERIFY_OK`。`--check` 仅核对模块、动态库、Python 3.10、OpenMM 8.3.1 与 HIP 插件注册，不保证计算节点能运行。提交后使用 `squeue -j 作业号` 和 `sacct -j 作业号 --format=JobID,State,ExitCode` 核对本次作业，检查 `slurm-作业号.out` 和 `openmm-verify.log`；仅 Slurm 正常结束、退出码为零且 HIP 标记与有限能量俱全时报告验证通过。自有 `--input-script` 不承诺上述标记，按用户明确的验收标准核查。旧结果只归档 `openmm-verify.log` 与 Slurm 日志，不移动包内源文件。

# troubleshooting

导入错误先查绝对解释器和包来源；HIP 不可用时分别查插件和计算节点运行时，不能静默切到 CPU 再报告 HIP 验证成功。

# prepare_inputs

默认在包旁暂存 `examples/init/abacus/fcc-Al-pw/` 中的四个输入，从 `init.json` 派生 `smoke.json`；只修改验证副本。`--case-dir` 仍须满足该铝用例的文件名和目录约定。

## package_preparation

运行脚本不下载或安装软件包，请先准备可信的软件包。优先检查并复用已有归档或解压目录；仅缺失或用户要求重下时，使用本卡元数据中对应构建的默认 `installation.packages[].package_url`，或选择已指定的同构建地址，按软件卡的归档名以 `curl -f -C - -o` 下载并检查退出码。需要代理时，从运行环境安全提供 `DCU_DOWNLOAD_PROXY`，只在下载子 shell 内设置 `http_proxy`、`https_proxy`、`ftp_proxy`。退出后恢复原值，在原 shell 中清除不再需要的代理变量；不要把代理值、凭据或临时认证地址写入仓库、作业脚本和日志，也不要直接加载会重置模块或带凭据的外部构建脚本。

用 `tar -tzf` 检查归档格式、实际单一顶层目录和路径安全，拒绝绝对路径、`..`、异常链接及意外布局；仅按本卡明确说明排除已知的不安全归档条目。仅在目标目录不存在时于归档所在目录解压 `tar -xzf`，使用真实解压目录的绝对路径，不以文件名推定路径。不要覆盖已有软件包、算例或结果；默认只把必要输入复制到包旁独立的验证目录。

## source_package_and_case

以下为源版本记录，不代表目标集群已验证。下载命令使用 Installer 解析的包地址。手工执行时将所选构建的 `package_url` 传给示例中的地址变量。

优先使用已有归档；缺失时按[共用准备规则](#package_preparation)下载，不覆盖现有文件：

```bash
curl -f -C - -o dpgen-v0.14.0.dtk2604-17Nov2026.tar.gz "$PACKAGE_URL"
```

先用 `tar -tzf` 检查单一顶层目录及绝对路径、`..` 等异常；仅在目录不存在时解压。此包含 `dist/dpgen-0.14.0-py3-none-any.whl`，没有 `env.sh` 或计算二进制；DP-GEN 是 Python 工作流编排工具。`examples/init/abacus/fcc-Al-pw/` 包含 `init.json`、`Al.STRU`、`INPUT.rlx`、`Al_ONCV_PBE-1.0.upf`，约 90 KB。默认暂存到包旁独立目录，使用 JSON 结构派生仅含 `stages: [1]` 的 `smoke.json`，不覆盖源文件或用户修改。无需 `machine.json`：只生成 ABACUS 结构和松弛任务输入，不调用外部 ABACUS；本卡 Slurm 运行器仍要求预留 1 DCU，DP-GEN 本阶段实际只使用 CPU。

Python 使用独立环境：优先核对可复用的独立 Conda/venv，修改依赖会影响共享环境时新建，推荐 `DPGEN_v0.14.0_ENV_python3.12`。安装前核对 wheel METADATA、解释器标签、依赖解析计划；用目标绝对解释器安装**此包内** wheel，检查 `pip check`、DP-GEN 与主要依赖的导入、包版本及安装文件归属。同名环境不兼容时不得覆盖或修改系统/base 环境。此包是纯 Python wheel，不要求把 DAS Torch 或 DTK 编译模块引入本阶段；不要因为压缩包名含 `dtk2604` 就擅自安装计算框架。把 `--python` 指向绝对解释器，控制台入口必须在同环境的 `bin/dpgen`。源站点验证过独立环境可复用，其已安装 wheel 与包内 wheel SHA256 一致；该环境 `pip check` 报告可选 pytest 缺少 pygments，属于已知环境缺项，不能宣称整体依赖完全通过。新增环境须分别验证。

# launch

工作目录内运行与隔离解释器同环境的 `dpgen init_bulk smoke.json`；这一步不启动 ABACUS。

运行本原语时，默认必须执行 `module load sghpc-mpi-gcc/26.3` 和 `module load sghpcdas/25.6` 加载 MPI 和 DTK 运行环境。

# cluster_execution

在隔离 Python 安装包内 DP-GEN wheel，把绝对解释器设为 `APP_PYTHON`。本阶段实际使用 CPU；下面申请的一个 DCU 只是当前本卡运行器的分区约束。

仅召回本卡，设置 `include_execution_assets: true`，把校验通过的 `content.execution_assets` 按相对路径落到执行工作区。`APP_DIR` 是这些资产的根目录，包含同一套 `scripts/`。不要从原语检索结果的索引路径直接读取脚本，也不要单独执行 `adapter.py`。

`PACKAGE_DIR` 是可信软件包的实际解压目录。用 `sinfo -h -o '%P|%G|%c|%t'` 核实 `PARTITION` 的可用节点、`dcu` GRES、CPU/DCU 比例与可申请数量；拓扑不唯一时明确指定分区，比例不一致或资源不足时先解决问题，不猜测。登录节点须具备 Python 3.10 或兼容版本、Bash、`sinfo`、`ldd` 和本卡所需模块及工具。

在登录节点仅预检并生成或复用 `dpgen-verify.slurm`，不会启动计算作业：

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app dpgen --dcus 1 --python "$APP_PYTHON" --partition "$PARTITION" --check
```

仅在获得本次提交授权后，用同样的输入和资源提交。运行器会传入软件包的绝对路径，不要从 Slurm 暂存脚本路径推断，也不要对生成的脚本直接调用 `sbatch`。提交依赖 `sbatch`、`scontrol`，取消依赖 `scancel`。已有脚本只有内容一致才会复用；不一致时用 `--script-name` 另选文件名，不覆盖。

```bash
python3 -B "$APP_DIR/scripts/generate.py" "$PACKAGE_DIR" --app dpgen --dcus 1 --python "$APP_PYTHON" --partition "$PARTITION" --submit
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

包旁 `<包目录名>-verify/` 或明确指定并符合布局的 `--case-dir`。

## artifacts_to_inspect

查看 `dpgen-verify.log`、`Al.STRU.02x01x01/00.place_ele/{STRU,INPUT}` 和 `Al.STRU.02x01x01/param.json`。

## completion_checks

确认日志确实到达 `Current stage is 1`，指定输入为本次生成且非空，Slurm 日志带 `DPGEN_SMOKE_OK`。不要把生成输入当成下游求解结果。

`--check` 对比目标环境已安装 DP-GEN 文件与包内 wheel，并验证关键依赖导入，不执行提交。`--submit` 后检查 `sacct` 为 `COMPLETED/0:0`、`Al.STRU.02x01x01/00.place_ele/STRU`、`INPUT` 和 `param.json` 非空、日志含第一阶段与 `DPGEN_SMOKE_OK`。这仅证明 DP-GEN 能生成 ABACUS 输入，不代表 ABACUS 求解、DP-GEN 完整主动学习或 GPU 工作流通过；后续环节应独立验证。

# troubleshooting

核对 wheel、绝对解释器与 `bin/dpgen` 是否同环境；对输出缺失检查体系模板和文件引用，不为当前阶段盲目加装 DTK、DAS 或 ABACUS。

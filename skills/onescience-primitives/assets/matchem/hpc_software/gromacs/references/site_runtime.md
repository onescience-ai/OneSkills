# GROMACS：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-gromacs-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-gromacs-adaptive-slurm/references/gromacs.md`、`onesc-ai/skills/onescience-gromacs-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源包均为 GROMACS 2024.1 DCU 构建，各自带 `env.sh`。预检与作业用一致 MPI/DTK 模块，以及 `libcudart.so.12`、`libcufft.so.11` 等站点兼容库。

## 算例和适配边界

可经 `--modulepath`、`--mpi-module`、`--dtk-module`、`--dtk-cuda-lib-dir` 调整已核实的站点环境。包内已有 `benchBNC.tpr`，无需为此路线解包其它示例归档。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

### 两个独立的软件包

仅当压缩包缺失或用户要求重新下载时下载，分别保存和解压，不覆盖已存在目录：

```bash
curl -f -C - -o Gromacs-v2024.1.dtk2604-17Apr2026.tar.gz "$GROMACS_SERIAL_PACKAGE_URL"
curl -f -C - -o Gromacs-v2024.1_mpi.dtk2604-17Apr2026.tar.gz "$GROMACS_MPI_PACKAGE_URL"
```

压缩包和解压目录位于同一上级目录。解压前用 `tar -tzf` 检查顶层目录与路径，拒绝绝对路径、`..` 和意外布局；仅在目标不存在时运行 `tar -xzf`。单进程包包含 `bin/gmx`，MPI 包包含 `bin/gmx_mpi`，各自都带 `env.sh` 和 `examples/benchBNC/benchBNC.tpr`；别把一个包用于另一变体。自有算例目录需包含 `.tpr`；超过一个时通过 `--tpr` 明确指定输入文件。不必解压 `benchBNC.zip`。

### 运行环境及验收

默认使用 `module use /work2/share/sghpc_sdk/modulefiles/`、`sghpc-mpi/26.10-gcc` 和 `compiler/dtk/26.04`，随后加载**所选软件包**的 `env.sh`。包内二进制依赖 `libcudart.so.12` 和 `libcufft.so.11` 等 DTK 兼容库，库目录从模块的 `DTKROOT` 推导；不同站点先检查 `module avail`、`ldd`，必要时显式指定 `--modulepath`、`--mpi-module`、`--dtk-module` 或 `--dtk-cuda-lib-dir`。可向维护方核对站点模块配置，但不能直接加载站点编译脚本：它清空模块、设置含凭据的代理并开启命令跟踪。不要记录或传播其凭据。

单进程版调用 `gmx mdrun -s 输入.tpr -deffnm gromacs-verify -nb gpu -ntmpi 1`；MPI 版调用 `gmx_mpi mdrun` 并用 `srun --mpi=pmix` 每 DCU 启动一个进程。本卡运行器根据分区计算 `-ntomp`，多 DCU 绑定每进程一个 DCU。真实包在当前登录节点已通过动态库预检与 `--version` 检查；这不证明目标计算节点的 GPU 加速运行可用。适配器只将 `gromacs-verify` 命名的计算输出及旧 Slurm 日志归档，不移动 `.tpr`、`.zip` 或提交脚本。作业结束后结合 `sacct`、`slurm-作业号.out`、`gromacs-verify.log` 和实际结果判断是否正常完成；退出码非 0、日志有致命错误或未得到预期结果均不能宣称验证通过。

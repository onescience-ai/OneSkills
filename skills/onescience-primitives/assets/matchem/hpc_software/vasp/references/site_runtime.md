# VASP：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-vasp-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-vasp-adaptive-slurm/references/vasp.md`、`onesc-ai/skills/onescience-vasp-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源材料对应 VASP 6.4.2 DCU 构建。包应有 `env.sh` 及实际选用的二进制；源环境加载 `sghpc-mpi/26.10-gcc`、`compiler/intel/2021.3.0`、`mpi/intelmpi/2021.3.0`，可用 `--modulepath`、`--mpi-module`、`--intel-module`、`--intelmpi-module` 显式调整。

## 算例和适配边界

`I_MPI_FABRICS=shm` 与 `HSA_FORCE_FINE_GRAIN_PCIE=1` 来自源适配器的单节点设置，不是其它 VASP 构建的通用要求。启用续跑时先检查归档规则。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

### 软件包及算例

仅在用户要求或压缩包缺失时于预定目录下载，不覆盖已有包：

```bash
curl -f -C - -o dcu-vasp642-25Aug2026-dtk2604-all.tar.gz "$PACKAGE_URL"
```

解压前用 `tar -tzf` 确认归档实际顶层目录，拒绝绝对路径、`..` 或异常布局。仅在目标目录不存在时从压缩包所在目录执行 `tar -xzf`；解压目录与压缩包同级，使用实际顶层目录的绝对路径作为 `PACKAGE_DIR`。不要仅凭压缩包名推断目录。

默认算例为 `PACKAGE_DIR/case`，也可通过 `--case-dir /绝对路径/算例` 指定。要求 `INCAR`、`POSCAR`、`POTCAR`、`KPOINTS` 和 `env.sh`、`bin/vasp_std`；指定 `--executable vasp_gam` 或 `vasp_ncl` 时检查对应文件。不要修改用户算例或包内旧 `vasp.slurm` 来强行获得通过结果。需调整参数时说明原因并创建独立验证副本。

### 运行环境和验收

适配器默认使用 `module use /work2/share/sghpc_sdk/modulefiles/`、`sghpc-mpi/26.10-gcc`、`compiler/intel/2021.3.0` 和 `mpi/intelmpi/2021.3.0`，再加载包内 `env.sh`。模块不匹配时检查 `module avail` 与 `ldd`，通过 `--modulepath`、`--mpi-module`、`--intel-module`、`--intelmpi-module` 显式指定经确认的替代环境。单节点脚本使用 `I_MPI_FABRICS=shm` 与 `HSA_FORCE_FINE_GRAIN_PCIE=1`；后者在一个包内算例中与成功进入主循环相关，但不是普适结论。Slurm 分配的 DCU 设备可见性以实际环境为准。

单 DCU 或多 DCU 用 `--dcus N`；多 DCU 每 MPI 进程绑定一个 DCU。依赖非空 `WAVECAR`、`CHGCAR` 的重启算例要注意它们在重跑时会被归档。用 `squeue`、`sacct`、`slurm-作业号.out` 和 `OUTCAR` 跟踪与检查；只有终态正常、退出码 0、无 VASP 致命错误且最终结果满足用户期望，才能报告验证通过。`sbatch` 接收、HIP 初始化、FFT 规划或 `DAV` 迭代都只是中间状态。

## DTK 26.04 构建的隔离运行验证

105 原子硼结构 HSE06 算例在 DCU 上曾依次暴露动态依赖、设备枚举、架构数据、FFT 内核和栈空间问题。复现时使用正式作业的隔离入口验证以下要求。

- HIP 动态加载 `libamd_comgr.so`、`libhsa-runtime64.so` 和 `libhydmi.so`。暂存时保留对应版本文件及无版本别名。设备枚举还需要当前账号的 NSS 信息、已分配的设备和必要的只读内核接口。该站点补充 `/sys/dev/char` 后，`hipGetDeviceCount` 返回一张卡。
- MKL 动态加载同版本的 `libmkl_def.so.1`。设备报告的 `gfx_target_version=90306` 对应 `gfx936`，该构建需要匹配的 `rocblas/library_gpu5/` 数据。
- 补齐配套的 `sgFFT_B12.hsaco` 后，该算例的 `48³` 和 `96³` FFT 计划均创建成功。随后放开进程栈并设置 `OMP_STACKSIZE=256M`，同一输入通过首个电子步。两项栈设置在同一次尝试中调整。
- 最终作业退出码为零，`OUTCAR` 记录电子迭代达到 `NELM=15` 后仍未满足 `EDIFF=10⁻⁶ eV`。报告结果时保留这一收敛状态。

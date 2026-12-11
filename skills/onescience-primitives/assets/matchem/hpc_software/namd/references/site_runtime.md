# NAMD：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-namd-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-namd-adaptive-slurm/references/namd.md`、`onesc-ai/skills/onescience-namd-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源 NAMD 2.15a1 包根目录提供 `namd2`，无 `env.sh`。源环境使用 `mpi/openmpi/openmpi-4.0.5-gcc7.3.1` 与 `compiler/dtk/26.04`；其它环境须重新预检。

## 算例和适配边界

源适配器不照搬原 `namd2_run.sh` 的个人路径和设备号，也不承诺多 DCU、多节点能力。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

下载来源与同级解压遵循 [共用包准备规则](../usage.md#package_preparation)：

```bash
curl -f -C - -o NAMD-2.15a1.dtk2604-09Apr2026.tar.gz "$PACKAGE_URL"
```

包的可执行文件是根目录 `namd2`，没有 `env.sh`。默认从 `examples/apoa1/` 复制 `.pdb`、`.psf`、两个参数文件到包旁 `<包目录名>-verify/`，将原 `apoa1.namd` 复制成独立 `namd-verify.namd`，在末尾覆盖为 `numsteps 10` 和 `outputname namd-verify`。原配置写 `/usr/tmp/apoa1-out`，绝不可直接运行而污染共享目录；生成的验证配置不可覆盖已有不同内容。自有配置需将最后的 `outputname` 定为 `namd-verify`，并核实配置没有其他写出共享路径或依赖旧输出的指令。

默认加载 `module use /work2/share/sghpc_sdk/modulefiles/`、`mpi/openmpi/openmpi-4.0.5-gcc7.3.1` 和 `compiler/dtk/26.04`；当前站点使用 `sghpc-mpi/26.10-gcc` 时缺少 `libopen-pal.so.40`、`libopen-rte.so.40`，改用前者后登录节点动态库预检通过，**尚未证明计算节点运行兼容**。包内 `namd2_run.sh` 使用旧站点路径、`module purge` 及旧 ROCm 模块，**不要直接 source**；现场模块不符时先用 `module avail` 查找，明确传 `--modulepath`、`--mpi-module`、`--dtk-module` 并重新预检。

可参考站点维护方提供的单进程 `mpirun`、`++ppn`、CPU 亲和性及 `+devices 0` 启动方式；该脚本属于**另一份构建**，其 4 DCU 资源请求、固定 `HIP_VISIBLE_DEVICES=2`、绝对程序路径及未确认的 DTK/代理环境均不照搬。当前适配器保持单节点单 DCU、`--cpus-per-task` 随分区计算，`mpirun -np 1` 并取 `++ppn=max(1, CPU数-1)`，预检同时确认 `mpirun` 可用。修改后的脚本默认命名 `namd-verify-mpi.slurm`，已有 `namd-verify.slurm` 不覆盖。作业由 Slurm 限定资源，不手工指定物理 DCU 编号；不推断多节点或多 DCU 的 Charm++ 配置。提交后检查本次 Slurm 终态、退出码、`namd-verify.log` 的正常结束标志和实际输出；错误或未完工不能报告验证通过。

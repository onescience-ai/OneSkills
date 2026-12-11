# GPUMD：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-gpumd-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-gpumd-adaptive-slurm/references/gpumd.md`、`onesc-ai/skills/onescience-gpumd-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源构建 GPUMD 4.6，默认使用 `sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04` 与包内 `env.sh`；不同站点通过核实后的模块设置调整。

## 算例和适配边界

默认 `run.in` 引用 `../nep_train/nep.txt`。验证目录的相对层级比归档名更关键，不可只复制 `run.in`。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

下载来源（仅缺包或用户要求重新下载时使用），获取与同级解压遵循 [共用包准备规则](../usage.md#package_preparation)：

```bash
curl -f -C - -o GPUMD-v4.6.dtk2604-09Apr2026.tar.gz "$PACKAGE_URL"
```

此包提供 `env.sh`、`bin/gpumd`、`example/gpumd_static/{run.in,model.xyz}` 与 `example/nep_train/nep.txt`。默认算例的 `run.in` 引用相邻 `../nep_train/nep.txt`，并包含一次最小的 `run 1`；适配器保留目录关系复制输入，生成脚本位于包旁 `<包目录名>-verify/gpumd_static/`。该算例还含最小化步骤，不能把它等同于完整应用性能测试。仅支持单 DCU。

默认先 `module use /work2/share/sghpc_sdk/modulefiles/`，加载 `sghpc-mpi/26.10-gcc` 和 `compiler/dtk/26.04`，随后 source 包内 `env.sh`。模块不存在时先检查 `module avail`，再明确传 `--modulepath`、`--mpi-module`、`--dtk-module`；不要直接加载包含代理凭据或模块重置的外部构建脚本。`--check` 只检查模块和动态库。提交后核对本次 `squeue`、`sacct` 状态与退出码及 `slurm-作业号.out`、`gpumd-verify.log`、`thermo.out` 等实际输出。终态成功且结果非空、无致命错误时才能报告运行验证通过；自有算例按其具体判据验收。

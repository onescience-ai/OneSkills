# AMBER：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-amber-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-amber-adaptive-slurm/references/amber.md`、`onesc-ai/skills/onescience-amber-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

AMBER 24 DTK2604 包使用 `amber.sh` 设置 `AMBERHOME`；源构建依赖 MPI、DTK 和 CUDA 兼容库。可用相应模块或兼容库参数覆盖已确认的站点差异。

## 算例和适配边界

源包某些其它二进制是构建机绝对软链接，不视为可移植。AmberTools Python 预检使用独立 Python 3.10 及正确的 `parmed` 来源，不修改共享环境。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

已有归档或解压目录优先复用，按 [共用包准备规则](../usage.md#package_preparation) 核查路径和链接。缺失时使用：

```bash
curl -f -C - -o AMBER-v24.dtk2604-13Nov2026.tar.gz "$PACKAGE_URL"
```

校验归档真实顶层目录后解压。此包包含三个指向构建机绝对路径的链接（`bin/pmemd.hip`、`bin/pmemd.hip.MPI`、`dat/leap/cmd/leaprc.protein.ff12pol`），不可依赖这些链接运行或认为包完全可搬迁。首次解压时用 `tar -xzf` 的三个精确 `--exclude` 排除这些条目，其他内容保持原样；若已有解压目录则不覆盖。验证始终使用包内真实文件 `bin/pmemd.hip_SPFP`；不覆盖、不重定向外部目标。`amber.sh` 在源文件时依照其自身位置计算 `AMBERHOME`，预检和批作业均通过本卡运行器传入的 `AMBER_PACKAGE_DIR` 加载，避免固定安装路径；无需直接加载包内 `scripts/env.sh`，其中有 `module purge`。已知此二进制依赖 MPI/DTK CUDA 兼容库；先加载站点 `sghpc-mpi/26.10-gcc` 与 `compiler/dtk/26.04`，并使用 DTK 的 CUDA 12 兼容目录。站点布局变化时核实后通过适配器参数覆盖，不能静默跳过动态库预检。不要直接 `sbatch` 自动生成的脚本，包路径需由本卡运行器传入。

默认最小算例 `example/gb_ala3` 含 42 原子、20 步；仅复制 `benchmark.in`、`benchmark.top`、`benchmark.rst` 到包旁 `<实际包目录名>-verify/`，不复制旧 `mdout`、`smoke.*`。在专用工作目录使用 1 个 DCU 运行 `pmemd.hip_SPFP`。批作业检查新的 `amber-verify.mdout`、`amber-verify.rst` 非空，`NSTEP = 20`、`Final Performance Info` 且无错误标志，并输出 `AMBER_SMOKE_OK`；最终由技能核对 `sacct` 的 `COMPLETED/0:0` 与本次日志。重跑由本卡运行器按作业号归档，源输入不覆盖。`--case-dir` 必须为专用工作目录，避免本技能的结果名与已有文件冲突。

### Python 隔离（仅 AmberTools Python 工作流）

`pmemd.hip_SPFP` 的默认冒烟不调用 Python，因此不为它创建环境。若用户要用 AmberTools Python 命令或 Python 算例，按独立环境准备：先核对已有专用 Python 3.10 环境与包内 `lib/python3.10/site-packages`，可安全复用则复用；否则用 Conda 创建 `AMBER_v24_ENV_python3.10`，无 Conda 时用 Python 3.10 `venv` 在可写环境目录创建同名环境。禁止向共享 base/系统 Python 安装或覆盖已有同名环境，依赖不足则明确报告，不从公网静默安装另一版本 AMBER。只在已核实环境中显式安装/配置确需的包，并用环境的绝对解释器传 `--python` 预检版本及 `parmed` 的来源。`amber.sh` 会将 AMBER 自带 Python 模块路径加入 `PYTHONPATH`，所以仅此项配置不证明 Python 已隔离；计算脚本及预检必须使用同一解释器。若另需 Python 驱动的生产算例，应单独定义输入、运行命令与结果判据，不把本 GPU 冒烟当作它的验证。

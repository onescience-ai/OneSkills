# DP-GEN：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-dpgen-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-dpgen-adaptive-slurm/references/dpgen.md`、`onesc-ai/skills/onescience-dpgen-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源包为 0.14.0 纯 Python wheel，无 `env.sh`；源建议独立 Python 3.12 环境。核查已安装文件与包内 wheel 一致、关键依赖可导入，缺依赖时不修改共享环境。

## 算例和适配边界

持久验收只依据实际产物和日志，不把源技能记载的环境路径、下载地址或其它任务的运行状态迁入。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

优先使用已有归档；缺失时按[共用准备规则](../usage.md#package_preparation)下载，不覆盖现有文件：

```bash
curl -f -C - -o dpgen-v0.14.0.dtk2604-17Nov2026.tar.gz "$PACKAGE_URL"
```

先用 `tar -tzf` 检查单一顶层目录及绝对路径、`..` 等异常；仅在目录不存在时解压。此包含 `dist/dpgen-0.14.0-py3-none-any.whl`，没有 `env.sh` 或计算二进制；DP-GEN 是 Python 工作流编排工具。`examples/init/abacus/fcc-Al-pw/` 包含 `init.json`、`Al.STRU`、`INPUT.rlx`、`Al_ONCV_PBE-1.0.upf`，约 90 KB。默认暂存到包旁独立目录，使用 JSON 结构派生仅含 `stages: [1]` 的 `smoke.json`，不覆盖源文件或用户修改。无需 `machine.json`：只生成 ABACUS 结构和松弛任务输入，不调用外部 ABACUS；本卡 Slurm 运行器仍要求预留 1 DCU，DP-GEN 本阶段实际只使用 CPU。

Python 使用独立环境：优先核对可复用的独立 Conda/venv，修改依赖会影响共享环境时新建，推荐 `DPGEN_v0.14.0_ENV_python3.12`。安装前核对 wheel METADATA、解释器标签、依赖解析计划；用目标绝对解释器安装**此包内** wheel，检查 `pip check`、DP-GEN 与主要依赖的导入、包版本及安装文件归属。同名环境不兼容时不得覆盖或修改系统/base 环境。此包是纯 Python wheel，不要求把 DAS Torch 或 DTK 编译模块引入本阶段；不要因为压缩包名含 `dtk2604` 就擅自安装计算框架。把 `--python` 指向绝对解释器，控制台入口必须在同环境的 `bin/dpgen`。源站点验证过独立环境可复用，其已安装 wheel 与包内 wheel SHA256 一致；该环境 `pip check` 报告可选 pytest 缺少 pygments，属于已知环境缺项，不能宣称整体依赖完全通过。新增环境须分别验证。

`--check` 对比目标环境已安装 DP-GEN 文件与包内 wheel，并验证关键依赖导入，不执行提交。`--submit` 后检查 `sacct` 为 `COMPLETED/0:0`、`Al.STRU.02x01x01/00.place_ele/STRU`、`INPUT` 和 `param.json` 非空、日志含第一阶段与 `DPGEN_SMOKE_OK`。这仅证明 DP-GEN 能生成 ABACUS 输入，不代表 ABACUS 求解、DP-GEN 完整主动学习或 GPU 工作流通过；后续环节应独立验证。

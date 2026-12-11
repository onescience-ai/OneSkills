# VASPKIT：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-vaspkit-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-vaspkit-adaptive-slurm/references/vaspkit.md`、`onesc-ai/skills/onescience-vaspkit-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源版本 1.5.1，包内 `bin/vaspkit`、`env.sh`、`utilities/` 和赝势目录。适配器用临时配置与短路径链接处理赝势引用，不更新用户家目录。

## 算例和适配边界

默认参考结构为 GaAs；格式和结果由实际构建输出决定。卡片不包含软件包、赝势或站点配置脚本。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

获取遵循 [共用包准备规则](../usage.md#package_preparation)，已有归档或解压目录优先复用。缺失时使用：

```bash
curl -f -C - -o vaspkit-v1.5.1.dtk2604-24Nov2026.tar.gz "$PACKAGE_URL"
```

按实际归档清单校验安全与顶层目录后解压，不从归档名推断软件目录。包内应含 `bin/vaspkit`、`env.sh`、`how_to_set_environment_variables`、`utilities/`、`potpaw54/` 和 `examples/seek_kpath/GaAs_bulk/POSCAR`。不要执行 `setup.sh`，它会改 `~/.bashrc` 和 `~/.vaspkit`。适配器只复制 826 字节的 POSCAR 到包旁 `<实际包目录名>-verify/`；任务 303 不运行 VASP，也无需复制参考输出。`env.sh` 按包位置设置 PATH；运行时创建临时 HOME，并基于包内模板生成 `.vaspkit`，进程退出即清理。LDA/PBE/GGA 路径优先检查 `$PWD/potpaw54/{potpaw,potpaw_PBE64,potpaw_GGA}`，否则使用 `$PACKAGE_DIR/potpaw54/` 下相应目录；有不同布局可用绝对路径环境变量 `VASP_LDA_PATH`、`VASP_PBE_PATH`、`VASP_GGA_PATH` 覆盖。因 VASPKIT 读取较长赝势路径时可能截断，配置里使用临时 HOME 下指向实际位置的短软链接；utilities 同理。模板中的 `.FASLE.`/`.FLASE.` 在临时配置里修正为 `.FALSE.`，不修改原包。

在 `--case-dir` 指定目录时必须使用专用算例工作目录，不得带已有 INCAR/POTCAR 或结果（除非已有 Slurm 作业日志可识别旧结果）。其 `POSCAR` 是输入，`KPATH.in`、`PRIMCELL.vasp`、`HIGH_SYMMETRY_POINTS`、`SYMMETRY`、`INCAR`、`POTCAR` 为此任务输出，会在重跑时按本卡的重跑规则归档。作业末尾要求 k 路径、原胞和 POTCAR 非空，日志不得包含错误标志，Slurm 日志含 `VASPKIT_SMOKE_OK`，`sacct` 显示 `COMPLETED`、退出码 `0:0`；不应把包内预置的参考结果当作本次运行证据。若无可用 DCU 分区，报告本卡运行器的资源限制，不把 CPU-only 工具伪称必须使用 DCU。此验证只证明轻量结构/k 路径功能可运行，不证明 VASP 本体或所有 VASPKIT 模块可用。

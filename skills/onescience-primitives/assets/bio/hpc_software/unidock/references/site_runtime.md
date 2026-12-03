# Uni-Dock：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-unidock-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-unidock-adaptive-slurm/references/unidock.md`、`onesc-ai/skills/onescience-unidock-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源构建 Uni-Dock 1.1.3，使用 `bin/unidock`、`env.sh`、站点 MPI、DTK26.04 和 CUDA 兼容库；经检查可用显式参数覆盖站点布局。

## 算例和适配边界

包内另有较大筛选示例，未由此适配器运行，不用于当前验证。输入分子与软件包不随原语交付。

## 源技能的站点细则

以下为源版本记录，不代表本集群已验证。`$PACKAGE_URL` 等变量由授权渠道提供；不收录源版站点分享链接、代理凭据和用户绝对路径。

包获取遵循 [共用准备规则](../usage.md#package_preparation)：优先复用已有归档或解压目录，缺失时按用户提供的精确地址下载，不覆盖已有文件。

```bash
curl -f -C - -o Uni_Dock-1.1.3.dtk2604-24Oct2026.tar.gz "$PACKAGE_URL"
```

先用 `tar -tzf` 核实实际单一顶层目录与路径安全，目标不存在时才解压。此包含 `env.sh`、`bin/unidock`、`examples/1a30_SDF/` 和更大的 `screening_test/`，默认只复制 `1a30_protein.pdbqt`、`1a30_ligand.sdf` 到包旁 `<包目录名>-verify/`；不运行带 `/tmp` 随机工作目录的原 Python 测试，避免无关 Python 环境和重复调度。加载 `sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04`、包内 `env.sh` 与 DTK CUDA 12 兼容库，预检和作业必须一致。模块布局改变需核查并显式使用 `--modulepath`、`--mpi-module`、`--dtk-module` 或 `--dtk-cuda-lib-dir`。

单 DCU 使用包内可执行文件、固定口袋坐标与种子，运行 `vina`、`fast`、`num_modes 1`；新的 `1a30_ligand_out.sdf` 必须非空、含 `Uni-Dock RESULT` 与有限合理能量（本包测试期望 -20 至 -1）。同时检查作业 `COMPLETED/0:0`、专用日志无致命错误且有 `UNIDOCK_SMOKE_OK`。只证明 GPU 单配体对接路径可运行，不代表结果具有药理价值。重跑由本卡运行器按旧作业号归档，不覆盖输入。

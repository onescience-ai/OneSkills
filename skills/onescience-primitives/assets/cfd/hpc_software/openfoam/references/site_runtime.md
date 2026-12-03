# OpenFOAM：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-openfoam-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-openfoam-adaptive-slurm/references/openfoam.md`、`onesc-ai/skills/onescience-openfoam-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源归档名不能用于推断 OpenFOAM 版本，实际目录为 `OpenFOAM-v2112-Opt/`，目标可执行文件位于 `platforms/linux64hipccDPInt32Opt/bin/`。使用与包 `env.sh` 匹配的 MPI 和 DTK。

## 算例和适配边界

站点 `bashrc` 初始化不能直接在 nounset 下运行；源适配器加载时临时放宽并恢复，不屏蔽命令失败。

## 源技能的站点细则

以下为源版本记录，不代表本集群已验证。`$PACKAGE_URL` 等变量由授权渠道提供；不收录源版站点分享链接、代理凭据和用户绝对路径。

按[共用包准备规则](../usage.md#package_preparation)优先复用已可访问的归档或解压目录。源技能记录的 `AMBER-v24.dtk2604-13Nov2026.tar.gz` 下载命令属于 **AMBER**，不可作为 OpenFOAM 下载源；源站点已有 `OpenFOAM-v2.2.dtk2604-15Nov2026.tar.gz` 及同名解压目录。若本地缺失，先获取经确认的正确 OpenFOAM 下载地址，不猜测或复用 AMBER 链接。包内实际布局为 `env.sh`、`OpenFOAM-v2112-Opt/` 和 `examples/cavity/`，不从归档名推断内部应用版本。

默认 cavity 是 20x20x1 网格、10 步至 `0.05` 时刻。仅复制 `0/{U,p}`、`constant/transportProperties`、`system/{blockMeshDict,controlDict,fvSchemes,fvSolution}` 到包旁独立目录，不复制已有网格、时间步或日志。先运行 `blockMesh`、再运行 `icoFoam`；本包的 `env.sh` source `OpenFOAM-v2112-Opt/etc/bashrc`，其初始化脚本不能在 nounset 下直接运行。预检与作业用相同模块加载，再通过条件块 source 环境，加载后恢复 nounset；**不要在生成脚本写 `set +e`**，也不要直接使用包内 `cavity3D/M/openfoam-cavity-run.sh` 中的硬编码个人路径和设备号。

验收要求本次 `constant/polyMesh/points`、`0.05/{U,p}` 非空，两段日志均包含独立 `End` 行且求解日志到达 `Time = 0.05`，无 `FOAM FATAL` 等致命错误；同时核对 Slurm `COMPLETED/0:0` 和 `OPENFOAM_SMOKE_OK`。数字时间目录和专用日志交由本卡运行器归档；旧网格位于 `constant/` 输入树内，本卡运行器的重跑快照会先将它复制到 `run_旧作业号/` 再重新网格化。此用例验证网格工具与求解器可用，并不单独证明 GPU 内核确实参与运算。

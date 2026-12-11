# ABACUS：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-abacus-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-abacus-adaptive-slurm/references/abacus.md`、`onesc-ai/skills/onescience-abacus-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源构建为 ABACUS 3.9.0.27，使用 `abacus_2g`、MPI、DTK 26.04、DTK CUDA 兼容库、FFTW 和 OpenBLAS。可按环境提供 `--fftw-lib-dir`、`--openblas-lib-dir`、`--dtk-cuda-lib-dir`。

## 算例和适配边界

PW 示例用 `Si_ONCV_PBE-1.0.upf`；LCAO 用 `Si.pz-vbc.UPF` 和 `Si_lda_8.0au_50Ry_2s2p1d`。优先使用已核实的 `--pp-orb-dir`；源技能 `prepare_dependencies.py` 单独负责准备依赖，不由适配器隐式联网。参考上游 `deepmodeling/abacus-develop` 的 `v3.9.0.27/tests/PP_ORB`，核对来源与文件哈希。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

包准备按 [共用规则](../usage.md#package_preparation) 优先复用归档/已解压目录。缺失时下载：

```bash
curl -f -C - -o Abacus-3.9.0.27.dtk26.04-04Nov2026.tar.gz "$PACKAGE_URL"
```

校验归档仅有安全相对路径和单一实际顶层目录后解压；不从归档名推断目录，不覆盖旧包。此包有 `bin/abacus_2g`、`env.sh`、`examples/si16_pw/` 和 `examples/lcao_Si2/`。`bin/abacus` 是包内相对软链接，提交直接使用真实二进制 `abacus_2g`。每模式只复制算例必要输入到包旁 `<实际包目录名>-verify/{pw,lcao}/`，不复制 `OUT.autotest/` 参考结果；重跑交由本卡运行器归档。

PW 算例将 `INPUT`、`STRU`、`KPT` 和 `Si_ONCV_PBE-1.0.upf` 分别暂存到工作目录与 `PP_ORB/`，维持原始 `STRU` 的相对赝势引用。LCAO 算例缺少 `Si.pz-vbc.UPF`、`Si_lda_8.0au_50Ry_2s2p1d` 两个上游测试数据，且 `INPUT` 引用不存在的 `../../../tests/PP_ORB`；工作目录内修改这两行指向本次 `PP_ORB/`，源包保持不变。运行前通过 `python3 -B "$APP_DIR/scripts/prepare_dependencies.py" "$PACKAGE_DIR"` 检查现有 `--pp-orb-dir`、`ABACUS_PP_ORB_DIR`、本站 ABACUS 构建树，再检查包内 `dependencies/PP_ORB`；全缺失时从官方 [deepmodeling/abacus-develop](https://github.com/deepmodeling/abacus-develop/tree/v3.9.0.27/tests/PP_ORB) 的 `v3.9.0.27/tests/PP_ORB` 下载至包内并校验文件 SHA-256。只验证 PW 时传 `--basis pw`，不获取不需要的 LCAO 数据。自定义来源使用 `--pp-orb-dir` 并验证文件内容/许可，不静默覆盖已有文件。适配器本身不联网，只有准备器负责获取。

运行时使用 `sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04`、包内 `env.sh` 和 DTK CUDA 12 兼容库；FFTW 和 OpenBLAS 优先由相同运行环境解析，若没有则选择已安装的可信库目录并用 `--fftw-lib-dir`/`--openblas-lib-dir` 显式传入，预检和作业必须加载一致。确实无可用版本时，在加载站点模块后执行准备器 `--build-missing-libs`：它从 FFTW 官方 3.3.10、OpenBLAS 官方 v0.3.21 下载固定源归档，核对 SHA-256 并在包内 `dependencies/` 编译，确认所需 SONAME；适配器仅在环境中解析不到对应库时自动加载包内构建产物。准备器不会尝试替换 MPI、DTK、GPU 驱动或编译器 ABI，构建失败、版本不兼容时报告阻断而非提交作业。包目录需可写，且编译工具和站点运行时须可用。

PW 输出 `OUT.autotest/running_scf.log`，LCAO 输出 `OUT.ABACUS/running_scf.log`；逐个确认本次日志存在、包含 `#SCF IS CONVERGED#`、`E_KohnSham` 与结束行 `Total  Time  :`，同时 `sacct` 为 `COMPLETED/0:0`、Slurm 日志含对应 `ABACUS_PW_SMOKE_OK` 或 `ABACUS_LCAO_SMOKE_OK`。预检 `ldd` 仅证明链接库就绪，不能替代计算。使用两个独立作业时分别记录结果，不混用旧输出。

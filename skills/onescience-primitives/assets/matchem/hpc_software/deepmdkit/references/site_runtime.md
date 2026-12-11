# DeepMD-kit：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-deepmdkit-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-deepmdkit-adaptive-slurm/references/deepmdkit.md`、`onesc-ai/skills/onescience-deepmdkit-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源归档名含 `3.2.0`，包内 wheel 为 `3.2.1.dev38+gd9decb7f9.d20261116` 构建；以 wheel 元数据和实际导入为准。源配置 `dtk2604` 与 DAS Torch/Triton 配套见本卡规格说明。

## 算例和适配边界

无包内 `env.sh`。在独立 Python 环境运行 `python -m pip check` 并核查导入路径；软件包、DAS 配置和权重不随本卡交付。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

复用已存在的 `deepmdkit-v3.2.0.dtk2604-17Nov2026.tar.gz`；否则遵循[共用准备规则](../usage.md#package_preparation)，从用户提供的地址下载且不覆盖已有文件：

```bash
curl -f -C - -o deepmdkit-v3.2.0.dtk2604-17Nov2026.tar.gz "$PACKAGE_URL"
```

解压前检查 `tar -tzf` 的单一顶层目录及路径安全；目录不存在时才解压。此包无 `env.sh`，包含 `dist/deepmd_kit-3.2.1.dev38+gd9decb7f9.d20261116-py37-none-linux_x86_64.whl`、`examples/water/se_e2_a/input_torch.json` 和 `examples/water/data/data_0`。仅在包旁独立目录复制水训练输入和一组数据，包内数据不可写。按 JSON 结构把训练/验证系统指向暂存数据，将步数和曲线/存档频率设为两步/每步，生成 `smoke.json`，不修改原输入。此包的 `examples/water/dpa2/frozen_model.pth` 与当前 wheel 推理签名不匹配，不用它作为验收依据。

使用独立 Python 环境：先核对既有项目环境，安装依赖可能影响共享环境时新建独立 Conda/venv，不修改 base、系统 Python 或其他任务环境。命名建议 `DEEPMDKIT_v3.2.0_ENV_python3.10`。先核对目标 Python 的 ABI、包内 wheel METADATA、pip 解析计划和 DAS Torch 的实际版本，缺少依赖时查已授权的离线源/镜像；不得用公共 PyPI 的 CPU/CUDA Torch 替换 DAS 版。使用目标解释器的绝对路径安装**此包内 wheel**，运行 `python -m pip check`，确认导入文件在独立环境内且与包内 wheel 一致。已有隔离环境满足这些核对时直接复用。

本卡 [DAS 配置](../spec.md#das_profile)仅摘录 `das-frameworks` 的 PyTorch/Triton DTK2604 明确配对、`dcc/gcvm/lib` 动态库路径和站点模块。选择实际 DTK 与 Python ABI 后用 Python 包元数据完整版本校验 Torch/Triton 配对，再测试 `torch.version.hip` 和 Triton runtime；`torch.__version__` 有时不包含 DAS 后缀。现有资料是候选匹配而非任意版本兼容保证。来源规则见站点 `das-frameworks` 的 `pytorch.md`、`triton.md` 和 `selection.md`，不要直接照搬其他 DTK 的规则或未验证下载链接。

单 DCU 作业强制进行 Torch GPU 张量运算，再在 `DP_BACKEND=pytorch` 下运行包内水体系两步 `dp train smoke.json`。提交后核验 `sacct` 状态与退出码、新生成的训练曲线及 checkpoint、`DEEPMDKIT_DCU_OK` 和 `DEEPMDKIT_SMOKE_OK`。成功只证明短程 GPU 训练链路可用，不代表模型达到科学精度。

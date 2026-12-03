# RELION：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-relion-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-relion-adaptive-slurm/references/relion.md`、`onesc-ai/skills/onescience-relion-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源包为 RELION 5.0；基线使用 `bin/relion_image_handler`、`env.sh` 与 `sghpc-mpi/26.10-gcc`，经核实可指定 `--modulepath`、`--mpi-module`。

## 算例和适配边界

例子源文件本身就是已有图像，不能把它作为本次程序输出证据；使用生成的新文件。

## 源技能的站点细则

以下为源版本记录，不代表本集群已验证。`$PACKAGE_URL` 等变量由授权渠道提供；不收录源版站点分享链接、代理凭据和用户绝对路径。

下载来源与同级解压遵循 [共用包准备规则](../usage.md#package_preparation)：

```bash
curl -f -C - -o RELION-v5.0.dtk2604-17Apr2026.tar.gz "$PACKAGE_URL"
```

包内提供 `env.sh`、`bin/relion_image_handler` 和 `examples/Select/job009/class_averages.mrcs`（小型已有图像）。默认复制到包旁 `<包目录名>-verify/`，执行 `relion_image_handler --i ... --o relion-verify.mrcs --multiply_constant 1`，不覆盖源文件；自有图像用 `--case-dir`、`--image`。这是 **CPU 图像处理冒烟测试**，即使在 DCU 分区运行也不能证明 GPU 精修、重构、MotionCorr 或 Python 扩展可用；缺少完整 GPU 算例时须向用户说明验证范围。RELION 的可选 Python 模块也不因为此测试而自动安装 PyTorch。

默认 `module use /work2/share/sghpc_sdk/modulefiles/`、`module load sghpc-mpi/26.10-gcc`，随后 source 包内 `env.sh`；不符时 `module avail` 并明确选择模块。`--check` 只检查模块与库。授权提交后检查本次 `sacct` 终态、退出码、`slurm-作业号.out`、`relion-verify.log`，并确认新的 `relion-verify.mrcs` 非空；不得用包内现有图像或历史日志代替本次运行结果。

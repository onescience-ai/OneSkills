# OpenMM：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-openmm-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-openmm-adaptive-slurm/references/openmm.md`、`onesc-ai/skills/onescience-openmm-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源包包含 OpenMM 8.3.1 CPython 3.10 wheel、`libOpenMM.so` 与 HIP 插件；环境按包 `env.sh` 和站点 MPI 构建核对。

## 算例和适配边界

核查实际导入位置与解释器；复用兼容的隔离环境，不向共享 base 或系统 Python 安装，也不以同名公网包替换目标 wheel。

## 源技能的站点细则

以下为源版本记录。包地址默认值见本卡元数据的 `installation.packages[].package_url`。示例中的地址变量使用 Installer 针对所选构建解析的值。

### 软件包

仅在压缩包不存在或用户要求重新下载时获取，不覆盖已有文件。需要代理时，从执行环境安全提供 `DCU_DOWNLOAD_PROXY`，在子 shell 中临时设置三种代理；不把代理地址或凭据写入技能、脚本、日志或 Conda 配置。子 shell 退出即恢复此前的代理变量，任务结束后在原 shell 中清除不再需要的 `DCU_DOWNLOAD_PROXY`。代理失效时重新获取当前值，不能固化旧值：

```bash
(
  if [ -n "${DCU_DOWNLOAD_PROXY:-}" ]; then
    export http_proxy="$DCU_DOWNLOAD_PROXY"
    export https_proxy="$DCU_DOWNLOAD_PROXY"
    export ftp_proxy="$DCU_DOWNLOAD_PROXY"
  fi
  curl -f -C - -o OpenMM-v8.3.1.dtk2604-23Nov2026.tar.gz "$PACKAGE_URL"
)
```

先用 `tar -tzf` 检查实际顶层目录，拒绝绝对路径、`..` 和异常布局；仅当目标目录不存在时，在压缩包所在目录解压 `tar -xzf`。以解压后的真实绝对路径作为 `PACKAGE_DIR`，不从压缩包文件名推断。已检查的此版包包含 `env.sh`、`dist/openmm-8.3.1-cp310-cp310-linux_x86_64.whl`、`lib/libOpenMM.so`、`lib/plugins/libOpenMMHIP.so` 和 `examples/HelloArgon.cpp`。不同版包应先重新核实内容，当前适配器只接受此 wheel 布局。

### Python 环境和模块

先核对已有项目 Python 的解释器、版本、安装包及是否被其他任务共享。已有 Python 3.10 隔离环境满足要求且可安全使用时复用；安装/更改依赖会影响其他工作时才创建新环境。命名统一为 `应用名_v应用版本_ENV_python版本`，本版是 `OPENMM_v8.3.1_ENV_python3.10`。有 Conda 时用 `conda create -n OPENMM_v8.3.1_ENV_python3.10 python=3.10`；没有 Conda 时用 `python3.10 -m venv /可写环境根目录/OPENMM_v8.3.1_ENV_python3.10`，先确认 Python 3.10 与 venv/pip 可用。环境位置遵循项目或用户约定，不固定写在软件包内。同名环境已存在但不兼容时不得覆盖或擅自改动，应先确认其他可复用环境或与用户协商位置。不要修改共享 base、系统 Python 或 shell 全局配置。

无论默认冒烟测试还是 `--input-script` 指定算例，必须先将**这个包内**的 `dist/openmm-8.3.1-cp310-cp310-linux_x86_64.whl` 安装到选定的隔离环境，不能只依赖系统中同名包。wheel 的 METADATA 声明依赖 `numpy`；通过隔离环境的绝对解释器运行 `"/环境路径/bin/python" -m pip install "PACKAGE_DIR/dist/openmm-8.3.1-cp310-cp310-linux_x86_64.whl"`，先核对依赖解析，避免公网普通版覆盖 DCU 版。离线环境先检查已有依赖与包源，缺依赖时报告缺项，不静默扩大网络安装范围。核对解释器的 `sys.executable`、`sys.prefix`，确认实际导入的 OpenMM 来自目标环境且版本为 8.3.1、HIP 插件可加载；安装失败不得进入脚本生成或提交。将 `--python` 设为该解释器的绝对路径。

默认执行 `module use /work2/share/sghpc_sdk/modulefiles/`、`module load sghpc-mpi/26.10-gcc`，再 `source PACKAGE_DIR/env.sh`。找不到模块时先检查 `module avail`（不是 `module avile`），核对现场可用模块后用 `--modulepath`、`--mpi-module` 明确传入替代值。可向维护方核对站点模块选择，但不要直接 source 该脚本：它包含代理凭据相关设置、模块重置和命令跟踪，不能复制或泄露凭据。Slurm 作业重新加载相同模块，使用传入的包绝对路径和 Python 解释器，不依赖登录 shell 中 Conda 激活状态。

### 最小验证与验收

默认算例在包内 `examples/` 工作目录，参考 `HelloArgon.cpp` 的三粒子体系，以包内 wheel 的 Python API 执行十步并显式选用 `HIP`；能量须为有限值，日志须出现 `OPENMM_HIP_VERIFY_OK`。`--check` 仅核对模块、动态库、Python 3.10、OpenMM 8.3.1 与 HIP 插件注册，不保证计算节点能运行。提交后使用 `squeue -j 作业号` 和 `sacct -j 作业号 --format=JobID,State,ExitCode` 核对本次作业，检查 `slurm-作业号.out` 和 `openmm-verify.log`；仅 Slurm 正常结束、退出码为零且 HIP 标记与有限能量俱全时报告验证通过。自有 `--input-script` 不承诺上述标记，按用户明确的验收标准核查。旧结果只归档 `openmm-verify.log` 与 Slurm 日志，不移动包内源文件。

# purpose

消费已有的坐标、拓扑和力场参数，推进分子体系的时间演化。源卡不自动构建 PSF 或参数化新体系。

# supported_tasks

当前包默认暂存 `apoa1` 并派生 10 步短程验证；自有 `.namd` 仍要符合独立输出约定。

# input_schema

PDB 提供坐标，PSF 提供结构拓扑，参数文件给出力场，`.namd` 引用前三者并定义运行控制。结构原子顺序和力场引用必须相容。

# key_parameters

步数、步长、周期盒、输出与重启频率依目标配置决定；`numsteps 10` 是包内冒烟取值，`outputname` 是文件前缀。

# output_schema

日志记录能量与进度；`.coor`、`.vel`、`.xsc` 和 `.dcd` 等是否产生取决于配置。检查点与分析轨迹用途不同。

# validation_and_limits

正常短跑不验证长期稳定性、采样质量或多节点部署，不把已有轨迹当本次证据。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-namd-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-namd-adaptive-slurm/references/namd.md` 和 `onesc-ai/skills/onescience-namd-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

# execution_assets

设置 `include_execution_assets: true`，仅获取本卡白名单中校验通过的文件，按声明保留相对路径。复制脚本不表示已完成集群验证。

```yaml
execution_assets:
  - path: "scripts/generate.py"
    kind: "python_cli"
    purpose: "预检、生成 Slurm 脚本，获授权后提交并按需归档旧结果。"
    media_type: "text/x-python"
    sha256: "d44101c5801e3ec9d2375610d10536bd68f4dae95caaf219eafa4ea8b9ef49ce"
  - path: "scripts/adapters.py"
    kind: "other"
    purpose: "加载同目录的适配器并暂存算例输入。"
    media_type: "text/x-python"
    sha256: "fea755dad5dcf9537771d0e703f519f6f704a9d56bc9fabfe3d4600377baa019"
  - path: "scripts/adapter.py"
    kind: "other"
    purpose: "本软件的算例、运行环境、启动方式与归档判定，由同目录 `generate.py` 加载。"
    media_type: "text/x-python"
    sha256: "59ab649a157a52ef782b854a1d3c71d7ba3fed1f83e0eeb45be46bcf3d620c68"
```

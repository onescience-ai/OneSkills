# purpose

用已定义的力场和拓扑进行分子动力学。`pmemd` 消费已准备的输入；AmberTools 可用于准备或分析，本卡的 GPU 测试不验证其功能。

# supported_tasks

默认 `gb_ala3` 为 42 原子、20 步短程 MD。源适配器使用 `pmemd.hip_SPFP`；常规模拟需独立确定条件及验收。

# input_schema

`benchmark.in` 定义运行控制，`benchmark.top` 定义拓扑和力场，`benchmark.rst` 提供初始坐标或状态；原子数与顺序必须相符。

# key_parameters

积分步数、步长、溶剂及续跑设置来自控制文件。用同一拓扑解释重启；不要为满足 20 步标记修改科研任务。

# output_schema

`mdout` 给出进度与能量等运行记录，`.rst` 保存后续运行所需状态；`.mdcrd` 是按配置输出的轨迹。

# validation_and_limits

短程测试证明指定构建能运行默认算例；不证明科学采样充分，不覆盖 AmberTools 的 Python 环境或其它精度/并行构建。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-amber-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-amber-adaptive-slurm/references/amber.md` 和 `onesc-ai/skills/onescience-amber-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "722bf6e116e33bbcae8886acc4289c7911a960d18ee47e2bb3f8775bd6fa003d"
```

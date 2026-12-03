# purpose

用指定原子间势执行最小化和分子动力学。源示例消费现成 NEP 势，不训练势文件。

# supported_tasks

包内 `gpumd_static` 做最小化并执行 `run 1`；自有案例需独立确定目标及结果判据。

# input_schema

`model.xyz` 提供结构与元素；`run.in` 定义势及执行序列；`nep.txt` 是势参数。核对元素映射与相对于算例目录的引用。

# key_parameters

势文件、最小化设置、积分步长、系综、步数和采样输出影响结果；示例 `run 1` 不是正式模拟设置。

# output_schema

`thermo.out` 的列按软件构建和输出约定解释，日志记录最小化和运行进度；其它输出取决于 `run.in`。

# validation_and_limits

非空 `thermo.out` 与正常结束只验证当前输入和运行路径；不表示完成 NEP 训练、采样充分或性能达标。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-gpumd-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-gpumd-adaptive-slurm/references/gpumd.md` 和 `onesc-ai/skills/onescience-gpumd-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "eaa895fd5575623c7d42967b0550e4d39d27b6333ec3d441be3047deaf2785f9"
```

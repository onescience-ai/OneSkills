# purpose

为晶体计算准备结构和 k 路径。是输入处理工具，不是 DFT 求解器。

# supported_tasks

源技能覆盖任务 `303` 的体相晶体路径生成，默认 GaAs；其他后处理功能不在这条路线内。

# input_schema

`POSCAR` 提供晶格、元素和坐标；当前包的任务还需要可访问且经授权的赝势目录和 `utilities/`。

# key_parameters

`-symprec` 改变对称性识别容差，可能影响原胞及高对称点。源适配器默认 `1e-5`，不是所有结构的唯一取值。

# output_schema

`PRIMCELL.vasp` 是识别出的原胞，`KPATH.in` 和 `HIGH_SYMMETRY_POINTS` 是路径与标记；本路线还生成配套 `POTCAR` 等输入，并非能带或能量结果。

# validation_and_limits

路径产物生成只说明预处理完成。投递到 VASP 前应核对对称性判断、坐标约定及结构、赝势和 k 点之间的对应关系。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-vaspkit-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-vaspkit-adaptive-slurm/references/vaspkit.md` 和 `onesc-ai/skills/onescience-vaspkit-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "fdd169e552aba37d006a8205af2dd49579a93b814897e8ffcca7c15f069750a7"
```

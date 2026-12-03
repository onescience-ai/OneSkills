# purpose

在给定受体搜索区域内为配体生成候选结合构象并打分。对接分数是模型排序信号，不等于实验结合亲和力。

# supported_tasks

当前路线覆盖包内 `1a30_SDF` 的单配体验证，支持选择 `vina` 或 `vinardo`；不覆盖任意搜索盒或规模化筛选。

# input_schema

受体 PDBQT、配体 SDF 与定义区域的搜索盒；配体状态、受体预处理和盒位置须与目标任务匹配。适配器按固定文件名和参照算例装载。

# key_parameters

搜索盒中心/尺寸、打分函数、搜索模式、输出构象数和种子影响候选结果。适配器固定盒、`fast` 模式和 `num_modes=1`，不能用于任意体系而沿用这些值。

# output_schema

输出 SDF 含候选构象与 `Uni-Dock RESULT` 分数字段；`unidock-verify.log` 保存诊断。不同打分设置的数值不可直接解释为同一物理量。

# validation_and_limits

成功只说明当前单配体对接路线可运行；不证明口袋预测准确、分数可与实验对标或虚拟筛选已经完成。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-unidock-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-unidock-adaptive-slurm/references/unidock.md` 和 `onesc-ai/skills/onescience-unidock-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "fc76839d0f6ed538a91011ad161e9ef69ea5ff4683998af9c655bbbea907e76f"
```

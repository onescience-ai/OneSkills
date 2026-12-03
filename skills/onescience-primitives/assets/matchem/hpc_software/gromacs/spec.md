# purpose

对已定义拓扑、坐标和积分参数的分子体系执行动力学。源技能从已有 TPR 开始，不负责选择力场、构建体系或生成 TPR。

# supported_tasks

默认用 `benchBNC.tpr` 测试 `mdrun`；可传自有 TPR。`serial` 与 `mpi` 是执行变体，不是不同的物理方法。

# input_schema

`.tpr` 是运行输入，包含从拓扑、结构和运行参数得到的体系及控制信息；核对它对应目标体系和选定阶段。依赖 checkpoint 的续跑需另行明确，当前包装入口不代替续跑设计。

# key_parameters

积分步数、时间步长、温压控制和输出频率由 TPR 内设置决定。`--variant` 与 `--dcus` 改变资源与启动方式，不用于改变模型参数。

# output_schema

`gromacs-verify.log` 记录进度和结束；能量 `.edr`、轨迹 `.xtc`/`.trr`、结构 `.gro`、checkpoint `.cpt` 按所用算例和设置生成，不能一律要求所有类型。

# validation_and_limits

正常结束只说明指定轨迹阶段完成。平衡、采样和可复现性仍需围绕科研目标验证；预检或二进制 `--version` 成功也不证明计算节点的 DCU 路径正常。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-gromacs-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-gromacs-adaptive-slurm/references/gromacs.md` 和 `onesc-ai/skills/onescience-gromacs-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "3be666abf4ab2aaa1bc30340ed71a0d776c34b79711c210ba34c29c6b45d7a73"
```

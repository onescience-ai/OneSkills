# purpose

用网格和方程设置求解流场。本卡覆盖 `icoFoam` 的不可压缩层流瞬态 cavity 路线，不通用于所有 OpenFOAM 求解器。

# supported_tasks

先用 `blockMesh` 生成网格，再用 `icoFoam` 求解速度和压力；两步依赖同一工作目录，需分别检查。

# input_schema

`0/U` 和 `0/p` 定义初值及边界，`constant/transportProperties` 定义物性；`system/blockMeshDict` 定义网格，`controlDict` 控制时间和输出，`fvSchemes`、`fvSolution` 控制离散与求解。边界名称需与网格 patch 匹配。

# key_parameters

网格、时间步、终止时间、物性和离散设置影响解。源 cavity 使用 `20 × 20 × 1` 网格并到 `0.05`；这些是示例值。

# output_schema

`constant/polyMesh/` 存放网格，时间目录内 `U` 为速度场、`p` 为该求解器的运动学压力场；读取时以文件维度和 case 设置为准。

# validation_and_limits

两阶段正常结束说明网格与求解工具链可用，并不证明 GPU 内核参与、流场精度、网格独立性或其它求解器可用。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-openfoam-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-openfoam-adaptive-slurm/references/openfoam.md` 和 `onesc-ai/skills/onescience-openfoam-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "6f83ac2a2c4fcf333acd1eee89a46a311adf64b072cb812e0ecc4683c4cd507c"
```

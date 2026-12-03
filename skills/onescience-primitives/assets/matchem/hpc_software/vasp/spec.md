# purpose

对周期体系进行第一性原理电子结构计算，获取能量等电子结构信息。该卡主要面向已有输入的计算与运行验证；不替用户确定交换关联泛函、赝势或生产精度。

# supported_tasks

- 静态电子计算：固定结构，读取自洽能量与电子迭代信息。
- 带离子步或续跑的用户计算：只在已定义目标和输入完整时使用；源技能不替用户构建或验证这些科研设置。

# input_schema

- `POSCAR`：晶胞、元素顺序和坐标；`POTCAR`：与元素顺序和选定方法对应的授权赝势。
- `INCAR`：电子与离子计算控制；源适配器还要求 `KPOINTS` 描述 k 点采样。
- 续跑按实际设置保留兼容的 `WAVECAR`、`CHGCAR`；不要把历史文件混入从头计算。

# key_parameters

`ENCUT` 与 k 点采样影响基组和布里渊区采样精度；`EDIFF` 控制电子收敛。`NSW` 是否开启离子步要与静态或弛豫目标一致。源算例取值不构成生产推荐。

# output_schema

`OUTCAR` 记录实际参数、迭代及能量等结果，`OSZICAR` 提供迭代摘要。`CONTCAR`、`WAVECAR`、`CHGCAR` 等按计算设置解读，后二者也可能是下次计算的输入。

# validation_and_limits

只有本次计算按目标完成，才能检查其收敛与产物。HIP 初始化、FFT 规划或 `DAV` 出现都不是完成证据；一次正常结束也不能证明能量对截断或 k 点已经收敛。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-vasp-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-vasp-adaptive-slurm/references/vasp.md` 和 `onesc-ai/skills/onescience-vasp-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "1f2fe15d21ba1a0086977ec99b15b9ec4284326591c2e457ddb31b1e4082ca6c"
```

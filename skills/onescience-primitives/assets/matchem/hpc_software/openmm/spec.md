# purpose

在 Python 中定义体系、力与积分过程，然后用目标平台推进模拟。HIP 是执行平台，不是不同的分子模拟方法。

# supported_tasks

默认最小氩体系：三粒子、10 步。使用 `--input-script` 可以运行自有 Python 算例，但验收与输出由用户脚本约定。

# input_schema

API 任务使用粒子质量、力参数、初始坐标、积分器和平台；自有脚本的文件及拓扑依赖另行声明。核对单位和粒子顺序。

# key_parameters

力参数、积分步长、步数改变模拟。源示例显式使用 `VerletIntegrator` 与 `HIP`；步数和示例参数不是生产默认值。

# output_schema

默认脚本把 `Context.getState(getEnergy=True)` 返回的势能以 kJ/mol 写入日志；不默认生成轨迹。自有脚本按其输出配置解读。

# validation_and_limits

有限势能和 HIP 标记证明示例路径可执行，不证明力场精度或长程稳定性；插件注册不是计算节点运行成功。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-openmm-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-openmm-adaptive-slurm/references/openmm.md` 和 `onesc-ai/skills/onescience-openmm-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "e5d1af6d3199a22dd2c252488b395846f37405b1792717dd01a792366b0a617e"
```

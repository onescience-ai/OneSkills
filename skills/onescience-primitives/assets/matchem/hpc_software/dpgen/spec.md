# purpose

组织原子体系的构型与计算任务供下游标注。本卡的程序角色是输入生成，不是电子结构求解器。

# supported_tasks

源技能覆盖 `init_bulk` 使用 ABACUS 后端的第一阶段；不会执行结构松弛、DFT 标注或主动学习迭代。

# input_schema

`init.json` 是初始化入口；`Al.STRU`、`INPUT.rlx` 与 Al 赝势定义源结构、拟生成计算模板及元素引用。文件需为同一体系。

# key_parameters

源适配器将 `stages` 固定为 `[1]`；超胞和后端来自配置。案例的超胞与 Al 赝势不是其他材料的默认选择，本环节不需要 `machine.json`。

# output_schema

在示例的 `Al.STRU.02x01x01/` 下生成结构、输入及配置；这些是下游 ABACUS 任务资产，不含弛豫后物理结果。

# validation_and_limits

生成文件有效只能证明初始化第一阶段走通，不证明 ABACUS、DCU 计算或训练通过。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-dpgen-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-dpgen-adaptive-slurm/references/dpgen.md` 和 `onesc-ai/skills/onescience-dpgen-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "975f759ed3a6637b4f72bb736c3a71ad92d8f0053d6703470bdff58a9fa892f5"
```

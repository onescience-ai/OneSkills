# purpose

从有参考能量与原子力的构型拟合原子间势。训练产物不是独立的第一性原理标签，也不是天然可用于生产模拟的模型。

# supported_tasks

当前适配器只覆盖包内水数据的 PyTorch 短训练。独立泛化评估、冻结导出和推理不由该算例验证。

# input_schema

训练 JSON 指定模型及训练/验证数据；数据包含原子类型、坐标、晶胞和能量/力标签。核对帧数、原子顺序、元素映射、标签单位及数组对应关系。

# key_parameters

模型描述符、损失项和步数影响训练。源适配器派生两步、每步记录并保存的 `smoke.json`，且训练和验证指向同一示例数据，这不是泛化验证。

# output_schema

`lcurve.out` 是学习诊断，`model.ckpt.pt` 是 PyTorch checkpoint。部署所需模型格式和接口需单独确认。

# validation_and_limits

仅确认指定后端的两步训练和输出链路；不能用同源训练/验证数据声称泛化，也不以包内不匹配的冻结模型判断本 wheel 的推理能力。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# das_profile

`dtk2604` 使用 `compiler/dtk/26.04`、`sghpc-mpi/26.10-gcc` 及 DTK 下的 `dcc/gcvm/lib`。DeepMD-kit 使用下表的完整包版本配对；选定 Python ABI 后检查实际包元数据及 HIP 运行能力，不把同大版本视为兼容。

| PyTorch | Triton |
| --- | --- |
| `2.5.1+das.opt1.dtk2604` | `3.1.0+das.opt1.dtk2604.torch251` |
| `2.7.1+das.opt1.dtk2604` | `3.1.0+das.opt1.dtk2604.torch271` |
| `2.9.0+das.opt1.dtk2604` | `3.3.0+das.opt1.dtk2604.torch290` 或 `3.5.1+das.opt1.dtk2604.torch290` |

执行时以已校验的 `references/das_profiles.json` 为准，并保留其相对路径；迁移到其他 DTK 版本需新增经过核对的 profile，不混用现有 wheel。

# provenance

知识来自 `onesc-ai/skills/onescience-deepmdkit-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-deepmdkit-adaptive-slurm/references/deepmdkit.md` 和 `onesc-ai/skills/onescience-deepmdkit-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
  - path: "scripts/das_profiles.py"
    kind: "other"
    purpose: "读取本卡的 DAS/DTK 运行时配置。"
    media_type: "text/x-python"
    sha256: "ab119ed6d03c5bc918931b2321b24bad2f8709318881440e93848889e9fd77cd"
  - path: "references/das_profiles.json"
    kind: "template"
    purpose: "本卡的 DAS/DTK 版本配对与运行库配置。"
    media_type: "application/json"
    sha256: "5a3aab8023d8ed52368d3035f625efc922c80d5e23d0878ff97a253a0c67dffd"
  - path: "scripts/adapter.py"
    kind: "other"
    purpose: "本软件的算例、运行环境、启动方式与归档判定，由同目录 `generate.py` 加载。"
    media_type: "text/x-python"
    sha256: "f4b5c7c4d5b5265c6000ca072060ac934c28a80af4f352873940f462fb529f7a"
```

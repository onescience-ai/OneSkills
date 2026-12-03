# purpose

对冷冻电镜图像和图像栈执行处理。源卡只覆盖 `relion_image_handler`，不把这个软件组件测试扩展为成像流程验证。

# supported_tasks

读取一个小图像栈，以乘数 `1` 进行基本处理并另存。运动校正、分类、精修和三维重构不在这条执行路线内。

# input_schema

`.mrc` 或 `.mrcs` 文件；在合法文件名之外，确认头信息、图像尺寸和栈含义与任务匹配。

# key_parameters

`--multiply_constant 1` 是当前轻量验证的操作，不用于评估质量或改变分类结果；`--image` 用于选择输入文件。

# output_schema

`relion-verify.mrcs` 是另存图像结果，不是重构密度或精修模型；`relion-verify.log` 保存诊断。

# validation_and_limits

本次 CPU 基础图像测试不证明 GPU 精修、重构、MotionCorr 或 Python 扩展可用。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-relion-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-relion-adaptive-slurm/references/relion.md` 和 `onesc-ai/skills/onescience-relion-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "330d3b3a4ee8ae3c3db86f5b68537c71f693874de96e4c042ee7c92c901ad429"
```

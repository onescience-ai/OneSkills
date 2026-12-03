# purpose

将给定 FASTQ 读段映射到指定参考，生成 SAM 供后续分析。源技能专门覆盖 BWA-GASAL2 的 `gase_aln`，不等同于所有 BWA 子命令。

# supported_tasks

使用已有索引进行一次读段比对。缺索引时先另行准备，此适配器不生成索引。

# input_schema

同目录中放有参考 FASTA、同名前缀的 `.amb`、`.ann`、`.bwt`、`.pac`、`.sa` 和未压缩 FASTQ。索引必须与实际参考完全对应。

# key_parameters

适配器把首条 FASTQ 序列的长度作为 `gase_aln -l`；自有读段要另行确认该假设适用，不将首条记录的合法性外推到全文件。

# output_schema

`bwa-verify.sam` 是比对记录，`bwa-verify.log` 是诊断，`bwa-verify-time.txt` 是运行时间记录。SAM 含参考和读段坐标相关信息，不是变异调用结果。

# validation_and_limits

SAM 非空及日志正常只支持当前算例的运行验证，不证明比对准确率、参考适配性或下游结论。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-bwa-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-bwa-adaptive-slurm/references/bwa.md` 和 `onesc-ai/skills/onescience-bwa-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "b7111f4e065da28d58d5f94bf988cf74c886a59b093a133a3baf4d38eefbc98e"
```

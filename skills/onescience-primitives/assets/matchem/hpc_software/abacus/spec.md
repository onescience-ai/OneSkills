# purpose

使用周期体系电子结构求解器进行第一性原理计算。PW 用平面波展开，LCAO 使用数值原子轨道；两者的资源、输入依赖和误差来源不同。

# supported_tasks

- `pw`：包内 `si16_pw` 硅体系自洽验证。
- `lcao`：包内 `lcao_Si2` 硅体系自洽验证，需要匹配的数值轨道。两例结构和基组不同，默认不做数值对标。

# input_schema

`INPUT` 确定计算方法，`STRU` 描述晶胞、原子和元素文件引用，`KPT` 确定 k 点。两种路线均需要匹配赝势，LCAO 还需 `STRU` 引用的数值轨道；相对路径从工作目录可解析。

# key_parameters

`basis_type` 选择 PW/LCAO；PW 检查平面波截断与 k 点，LCAO 检查数值轨道质量及与赝势的配套关系；SCF 阈值按任务要求确定。`--basis` 只选择适配器路线，不负责改成物理上等价的用户输入。

# output_schema

各路线的 `running_scf.log` 提供电子迭代、`E_KohnSham` 与收敛信息。输出目录由输入及执行路线决定；日志内的能量必须连同体系与设置解释。

# validation_and_limits

两路线分别验收，不能借用旧结果或用一个分支的成功代表另一个。不同晶胞或赝势的示例结果不能直接拿来判断 PW/LCAO 精度差异。

## cluster_runtime

本卡入口只覆盖具备 `dcu` GRES 的单节点 Slurm 作业。`scripts/generate.py` 使用本卡同目录的 `adapter.py`，由其选择算例、运行环境、启动命令和可归档产物；预检与批作业使用同一套包环境。预检不安装依赖、不启动应用计算；计划提交的作业须有明确授权。Python 运行器需 3.10 或兼容版本，与软件本身要求的 Python 环境分别核对。

# provenance

知识来自 `onesc-ai/skills/onescience-abacus-adaptive-slurm/SKILL.md`、`onesc-ai/skills/onescience-abacus-adaptive-slurm/references/abacus.md` 和 `onesc-ai/skills/onescience-abacus-adaptive-slurm/scripts/adapter.py`。包构建与算例见 [使用说明](usage.md#source_package_and_case)；[站点参考](references/site_runtime.md) 留作来源核对。作业规则和运行脚本源自上游 `onesc-ai/skills/onescience-slurm-core`，已迁入本卡；本文不声称对当前集群或其他软件版本做过实跑验证。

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
    sha256: "b09f0e7f34d4789f09252f2acb4c82108f27a51daeb150cf2438e13fc8111763"
  - path: "scripts/verify.py"
    kind: "python_cli"
    purpose: "通过同目录运行器分派 PW、LCAO 或两次独立预检与验证。"
    media_type: "text/x-python"
    sha256: "cd47acef0df94512d46a1120dd8a8b56953e6c9acf30b5af3d626eab2867ef79"
  - path: "scripts/prepare_dependencies.py"
    kind: "python_cli"
    purpose: "按需取得固定版本 LCAO 数据或构建包内依赖；可能联网和写入，不随预检执行。"
    media_type: "text/x-python"
    sha256: "3a35c9e3e5627581218593cc50a6e54dca93af60f35165e4e2bfcfcb101cd7f7"
```

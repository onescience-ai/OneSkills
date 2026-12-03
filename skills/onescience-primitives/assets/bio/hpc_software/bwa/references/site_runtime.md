# BWA-GASAL2：来源版本、运行环境与算例补充

源技能：`onesc-ai/skills/onescience-bwa-adaptive-slurm/SKILL.md`；详细依据：`onesc-ai/skills/onescience-bwa-adaptive-slurm/references/bwa.md`、`onesc-ai/skills/onescience-bwa-adaptive-slurm/scripts/adapter.py`。Slurm 调度规则的上游来源为 `onesc-ai/skills/onescience-slurm-core/references/operations.md`。本页为资料摘要，不是软件包、站点配置或执行入口。

## 包与环境

源归档标记 `v0.1.dtk2604`，包含 `bin/bwa-gasal2`。源环境依赖站点 MPI、DTK 与 `libcudart.so.12`；确认替代目录后可传 `--dtk-cuda-lib-dir`。

## 算例和适配边界

示例读取源包的小 FASTQ 和完整参考索引；程序输入文件和参考索引资产不迁入原语。

## 源技能的站点细则

以下为源版本记录，不代表本集群已验证。`$PACKAGE_URL` 等变量由授权渠道提供；不收录源版站点分享链接、代理凭据和用户绝对路径。

下载来源与同级解压遵循 [共用包准备规则](../usage.md#package_preparation)：

```bash
curl -f -C - -o bwa-v0.1.dtk2604-09Apr2026.tar.gz "$PACKAGE_URL"
```

包内有 `env.sh`、`bin/bwa-gasal2`、`examples/target_batch.fasta` 的 `.amb/.ann/.bwt/.pac/.sa` 索引及 `SRR949537_10000.fastq`。默认复制到包旁 `<包目录名>-verify/`；根据第一个 FASTQ 记录确定 `gase_aln -l` 的读长，命令输出 `bwa-verify.sam`、`bwa-verify.log` 及专用时间文件。自有 FASTQ 若读长不一致，需另行核实算法参数，不能把首条读长当作全文件保证。

默认加载 `module use /work2/share/sghpc_sdk/modulefiles/`、`sghpc-mpi/26.10-gcc`、`compiler/dtk/26.04` 和包内 `env.sh`。此包需要 DTK 的 `libcudart.so.12` 兼容库，默认从 `DTKROOT/cuda/cuda-12/targets/x86_64-linux/lib` 加载；其他站点经核实后使用 `--dtk-cuda-lib-dir`。模块缺失先 `module avail`，再指定对应模块/路径。不要直接加载其他项目含凭据的构建脚本。单 DCU 作业结束后核对本次 `sacct` 终态与退出码、Slurm 日志、SAM 非空且具有预期记录，并检查错误日志；提交成功不是比对验证通过。

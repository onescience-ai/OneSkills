# 任务约束与产物目录

在确定任务根及派发产物步骤时使用本规则。技能的职责、授权、专业规格和验收条件沿用各自契约。

## 任务约束

- 将用户指定的目录、文件名和必须遵循的项目布局写入 `requirement_ledger` 的相应作用域，按原规则投影给受影响的步骤。通用目录按角色可写入 Task State 的可选 `task_layout`，例如 `{"scripts":"src","predictions":"results/forecast"}`。具体文件和原生接口仍写在当前步骤的专业输入。
- 按已有运行绑定、当前任务明确要求、任务要求沿用的项目布局、默认路径的顺序解析。新派发时显式要求覆盖对应默认项，其余项可继续用默认目录。项目原生的代码、数据或权重可以直接引用。任务根内相对路径以 `output_root` 解析，已授权的外部绝对路径保留其归属。远端路径使用已选站点上的对应路径。
- `prepare_step_context.py` 把解析出的目录投影为 `step_handoff.artifact_layout`。具体文件名、业务配置和已有产物引用仍沿用原字段。已有引用按原契约保留字段，只有原先要求 `sha256` 的引用继续做相应校验。

## 默认路径

| 角色 | 相对任务根的路径 |
| --- | --- |
| 模型结构、可复用脚本和配置 | `models/`、`scripts/`、`configs/` |
| 物化数据和处理数据 | `data/raw/<name>/`、`data/processed/<dataset_version>/` |
| 物化权重和训练权重 | `weights/pretrained/<name>/`、`weights/trained/<run_id>/` |
| 用户交付的预测、图表和报告 | `outputs/predictions/<run_id>/`、`outputs/figures/`、`outputs/reports/` |
| 原生评分输出和任务交付的评测明细 | `outputs/evaluation/` |
| 执行文本日志及 stdout/stderr | `logs/` 下按轮次、步骤和尝试绑定 |
| 通用状态与凭据索引 | `task_state_path`、`<task_dir>/.onescience/onescience.json`、同目录 Runsite 请求、回执和环境记录，`.onescience/experiment-ledger/` 按任务 ID 索引 |
| 训练和推理工作记录 | `<scope>/training/<run_id>/`、`<scope>/inference/<run_id>/` |
| 执行与评测记录 | `<scope>/{handoff,planning,runtime,evaluation,analysis}/` |

默认 `<scope>` 为 `task_state_path` 所在目录。Runtime 作业使用 `.onescience/runtime/<任务标识>/`，分轮时使用 `.onescience/round_<轮次>/runtime/<任务标识>/`。同一作业记录真实提交身份、运行参数和日志来源，训练/推理 manifest 引用它。原生数据与权重通过版本和路径引用。数据转换及训练拟合的变换参数跟随相应数据版本。最终交付使用任务要求的根目录和文件名，作业快照和调度证据使用管理目录。

- 处理数据的来源清单、提取参数、质量记录、样本划分和数据版本元数据跟随 `processed_data` 对应版本。资源解析和实际访问控制回执留在管理目录，按引用关联数据产物。
- 原生评分和逐样本输出使用 `evaluation_outputs`，管理目录的 `evaluation` 保存正式验收和决策回执。日志使用 `logs`，作业工作目录另行绑定。提供已解析路径给写入脚本和命令输出收集方，历史任务按原引用恢复。

## 按工作流应用

- **进化实验**。编排器在首次派发一次策略迭代时分配正整数 `round_index`，记入该轮采纳计划及属于该轮的 `active_step`，派发前保存 Task State。本轮规划、训练、推理、评测和分析使用状态目录内的 `round_<round_index>/` 作为 scope。一个迭代可有多个候选和种子，重试沿原步骤和 scope 递增 `attempt`。各轮保留策略、实际配置与变更依据、评测和后续决定。共用数据版本、权重、任务状态和父预算各有原归属。
- **论文复现**。按任务要求保留实现产物的目录与文件名。来源材料和唯一规格的默认工作根为状态目录内的 `paper2code_work/`，由 Paper Repro 在其下按论文身份定位。任务明确指定来源材料或规格位置时使用该绑定。论文规格只保存一份，各步骤引用它。
- **历史任务**。先读取已登记的 handoff、工作目录、作业记录和 manifest，沿原位置恢复。任务目录规则用于新绑定，保留已有作业身份、预算和冻结证据。

`round_index` 是文件归档身份。确认前的多次迭代可共享同一 Runtime `round_id`。独立确认、新协议和数据访问仍沿 [研究轮次契约](../../onescience-runtime/references/research_rounds.md)。

# File Handoff Contract

文件交接模式是多技能任务中 orchestrator 与 executor 之间的数据传递机制；`autonomous_mode` 下强制使用。它通过文件系统传递 step_handoff 和 execution_result，使 executor 可在原生独立上下文或非持久化临时技能上下文中运行，避免 orchestrator 上下文膨胀。

## 核心原则

1. **上下文隔离**：executor 读取 handoff 文件获取任务；使用原生独立调用或只挂载当前技能的非持久化上下文，不继承无关技能正文。
2. **持久化中间产物**：handoff 文件和 result 文件作为中间产物，可审查、可回放。
3. **路径绑定**：按[任务约束与产物目录](task_output_layout.md)选择当前步骤的交接根，持续引用已绑定路径。

## Handoff 文件格式

路径：`<handoff_dir>/<step_id>/<attempt>/request.yaml`

```yaml
task_id: "task-1"
step_id: "step-3"
attempt: 2
execution_skill: "onescience-coder"
step_goal: "实现 ResNet 模型定义"
execution_flags:
  autonomous_mode: true
  training_allowed: false
completion_scope: code_delivery
step_wallclock_budget_seconds: 1800
task_context:
  user_goal: "实现模型入口"
  constraints:
    - "使用 PyTorch"
inputs:
  target_dir: "models/"
  target_file: "models/model.py"
required_outputs:
  - "模型定义文件"
completion_criteria:
  - "模型类满足既定接口"
  - "代码可通过静态检查"
```

交接携带会话持续授权、禁止事项和输出根目录。已授权训练时才按分层契约添加 `tier_config`。

## Result 文件格式

路径：`<handoff_dir>/<step_id>/<attempt>/result.yaml`

```yaml
task_id: "task-1"
step_id: "step-3"
attempt: 2
execution_skill: "onescience-coder"
status: "success"
failure_category: null
completion_scope: code_delivery
result_identity: not_a_result
artifacts:
  - path: "models/model.py"
    description: "模型实现"
    lines: 156
observation:
  summary: "已完成模型定义，支持三种配置变体"
  completed:
    - "模型类定义"
    - "forward 方法实现"
  risks: []
  next_recommendation: "代码交付完成；本次禁止训练，运行/论文指标未验证"
events:
  - event_type: "repair_attempted"
    timestamp: "2026-08-12T10:30:01Z"
    description: "修复了 import 路径错误"
  - event_type: "retry_started"
    timestamp: "2026-08-12T10:31:00Z"
    description: "第 2 次重试"
```

status 取值：
- `success`：步骤完全完成
- `partial`：部分完成，有缺失项
- `failed`：执行失败
- `blocked`：遇到阻断，无法继续

## Orchestrator 侧的读写流程

### 写入 handoff

```
1. 选择 Next Step Spec
2. 将 step_handoff（含 attempt、step_wallclock_budget_seconds 字段）序列化为 YAML
3. 创建已绑定的步骤尝试目录
4. 先写入临时文件 <handoff_dir>/<step_id>/<attempt>/request.yaml.tmp
5. 确保内容完整写入（flush/fsync）
6. 原子重命名：将 .tmp 文件 rename 为 <handoff_dir>/<step_id>/<attempt>/request.yaml
```

准备请求并登记活动步骤后才启动业务命令。命令链应检查准备命令的退出码，可以用 `&&` 或 `subprocess.run(..., check=True)`。回执从已绑定的请求继承 `task_id`、`step_id`、`attempt` 和 `execution_skill`，由接收方对照活动步骤核验。登记可由 `context_selection.artifact_ids` 引用的产物时生成唯一 ID，重复登记同一产物复用已有 ID。修复历史状态只补缺失 ID，保留现有引用。

### 写入 task_state.json

```
1. 将当前完整 Task State（含 events、global_plan_version、observations 等全部字段）序列化为 JSON
2. 先写入临时文件 .onescience/task_state.json.tmp
3. 确保内容完整写入（flush/fsync）
4. 原子重命名：将 .tmp 文件 rename 为 .onescience/task_state.json
```

### 读取 result

带 `observation.in_flight_job` 的 `partial` 回执保存为在途 observation，写入 `active_step.in_flight_job`。列表下方的结果文件流程仅处理同一次尝试的正式结果。正式结果接受后清除在途引用。

```
1. Wait for executor 完成
2. 读取 <handoff_dir>/<step_id>/<attempt>/result.yaml
3. Parse execution_result（含 attempt、failure_category、events 字段）
4. 只将状态、result_identity、artifacts、observation 和 events 写入 Task State；完整日志和大文本保留在文件产物中
5. 原子写入 .onescience/task_state.json
```

### 历史交接

新任务的请求和回执留在原步骤尝试目录，保持计划和 manifest 的引用有效。历史目录
`.onescience/handoff/step_{step_id}.yaml`、对应回执及已有归档继续按原绑定读取。

## Executor 侧的读写流程

### 读取 handoff

执行器在启动时应：

1. 检查调用方本次绑定的请求路径。历史任务沿已绑定的旧路径读取。
2. 若存在，从文件读取 `step_handoff`
3. 若不存在，使用上下文传入的 `step_handoff`

### 写入 result

执行完毕后：

1. 将 `execution_result`（含 attempt、failure_category、events 字段）序列化为 YAML
2. 先写入临时文件 `<handoff_dir>/<step_id>/<attempt>/result.yaml.tmp`
3. 确保内容完整写入（flush/fsync）
4. 原子重命名：将 .tmp 文件 rename 为 `<handoff_dir>/<step_id>/<attempt>/result.yaml`
5. 同时在上下文输出中返回 `execution_result` 摘要（供 orchestrator 快速判断），不返回技能正文、references 或完整执行转录

## 目录结构

`handoff_dir` 取 `step_handoff.artifact_layout.handoff`。任务级默认 `.onescience/handoff/`，
进化步骤默认 `.onescience/round_<次数>/handoff/`。读回执核对任务、步骤、尝试及执行技能；
读取旧记录时兼容 `skill`、扁平文件和包装对象，缺省身份从已绑定的历史尝试解析。

## 与上下文 handoff 的关系

原生智能体 / skill 调用或非持久化技能挂载负责激活执行上下文，文件 handoff 负责传递步骤数据：

- **多技能任务**：默认使用文件 handoff；`autonomous_mode=true` 时强制使用
- **单技能单步骤任务**：可直接把结构化 `step_handoff` 传入当前技能执行上下文
- **已有 handoff 文件**：executor 优先读取文件，不再把同一大文本复制进调用上下文

## 幂等性与重试安全

- 每个 handoff 文件和 result 文件通过 `step_id + attempt` 组合唯一标识一次执行。
- orchestrator 在重新执行同一 `step_id` 时必须递增 `attempt`。
- executor 检查 `<handoff_dir>/<step_id>/<attempt>/result.yaml` 时：若 `result.attempt == handoff.attempt`，该步骤已执行完成，可直接复用结果，不重复执行。
- 原子写入（`.tmp → rename`）确保即使在写入中途进程崩溃，也只会留下 `.tmp` 文件，不会产生损坏的正式文件。

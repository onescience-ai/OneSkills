# 模型契约与执行交接

把会改变实现行为的事实写入目标阶段的 `detail_bundle.payload`。`implementation_spec` 服务模型代码或并行改造，`training_spec` 和 `validation_spec` 只传对应 owner 需要的模型约束。固定版本、接口和产物引用优先于长源码摘录。用户只要求方案时，返回设计内容供编排交付，执行阶段不进入计划。

| 内容 | 交接要点 |
|---|---|
| `intent_to_architecture` | 引用编排器当前设计意图、原始目标和反馈结论/证据 ID，将每个目标映射到结构需求、模块、归纳偏置、预期可验行为及限制。反馈为空时直接据原始目标设计，不强制先做实验诊断。 |
| `route` 与 `selected_candidate` | 选择和依据，落到模型/组件 ID、版本、可用入口及必需的扩展点。备选与不相容项可放入 `resource_preferences`。 |
| `modules` 与 `formula_mapping` | 模块图及输入输出流，公式定位到页/节/编号或源码符号，给出计算顺序、边界、mask、归一化、参数共享和梯度要求。 |
| `interfaces` 与 `tensor_contract` | 构造器和 `forward` 的参数/返回值，各轴含义、静态和动态形状、dtype、单位和坐标。rollout 附时间轴及反馈量，原子模型附周期边界、对称性和能量/力约定。 |
| `checkpoint_compatibility` | 固定配置和来源，逐项注明复用、重命名、重新初始化、拒绝及加载后的核对。 |
| `implementation_targets` 与 `verification` | 文件、符号、以及需保持的公共调用行为。列固定输入、对照对象、边界行为、容差来源和适用范围。把静态、数值和科学验收的证据分别交接。 |

按所需模型代码、显式 PP/TP 结构变更或已有入口复用描述动作，不指定或推荐执行技能。训练算法、数据生产或科研评估的专业缺口用 `depends_on` 引用所需产物，交编排器组织；不把论文出处缺口转换为自行采用的科研参数。

## 差异适配阶段示例

示例中用户要求替换公开预测头，沿用已有主干权重。由数据契约提供输出轴，具体科学参数按实际任务填写 `parameter_labels`。

```yaml
planner_id: onescience-model-design
covered_aspect: model_adaptation
plan_fragment:
  - stage_id: adapt_forecast_head
    goal: 通过上游支持的扩展点接入新的预测头并复用主干权重
    depends_on: []
    operation_type: adapt_model_architecture
    required_resources:
      - resource_type: contract
        query: 用户提供的输出张量契约及其轴与单位
        required: true
    expected_artifacts: [模型代码, 接口检查证据]
    completion_criteria: [提供原公共入口调用与权重键核对记录，证明主干可加载, 提供输出形状记录，证明新输出符合张量契约]
    fallback: 扩展点不存在时交回编排重选；主干键出现未约定差异时停止当前加载
    detail_bundle:
      bundle_kind: implementation_spec
      payload:
        route: adapt
        selected_candidate: 已绑定版本的用户模型与主干 checkpoint
        implementation_targets: [公开的模型构造入口, 预测头扩展点]
        tensor_contract: 沿用上游主干输入和已交接的输出张量契约
        checkpoint_compatibility: 严格核对主干键和形状，单列允许初始化的头部键
        verification: 用同一固定输入比较改造前后的主干输出，核验新头部的形状
    risk_notes: [头部载入差异应在检查证据中显式记录]
    parameter_labels: []
```

## 当前设计意图输入

`current_design_intent` 是编排交接语义，不另建一份用户需求权威。建议包含 `objective`、`original_intent_ref`、`feedback_conclusions[]`（结论、来源产物、适用范围、不确定性）、`existing_model_refs`、`constraints`、`allowed_changes`、`unresolved_questions`。也可通过既有交接字段表达同等内容。编排器负责组织来源，不能自行把统计现象升格成机制结论。Model Design 依据该意图完成结构设计，不负责判定下一轮是否训练。输出注明采用了哪些结论、哪些仍是待验设计假设；新旧意图冲突或结构需求超出允许差异时保留问题交回编排器。

结构与接口可放在同一份 `model_architecture_spec` 中，不强制另建接口文件。`intent_to_architecture` 引用当前意图并说明设计映射，不复制原始需求或全部反馈；已选方案的依据只写一次，`resource_preferences` 仅补充有用的备选比较。

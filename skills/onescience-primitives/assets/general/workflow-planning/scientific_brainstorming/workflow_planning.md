# when_to_use

Use this primitive when the task explicitly involves `scientific-brainstorming`, its scientific workflow, or its associated artifacts and data structures.

# when_not_to_use

- Use a more specific existing OneScience primitive when the task is already routed to a narrower model, component, dataset, or visualization primitive.
- Use an executor only when actual computation is required and the runtime dependencies are available.
- Do not use this primitive to bypass domain validation, credentials, or package installation requirements.

# planning_steps

卡在同类候选时分别尝试反转关键假设、把瓶颈改成约束、借鉴另一领域的机制；跨域候选只有可说明共同因果条件和本地可测反证时才进入方案。来源：Orchestra Research `773a52944ba4747a18bd4ae9ade53fff041adcbc`（MIT）`21-research-ideation/creative-thinking-for-research/SKILL.md`。

1. Identify the scientific object, data type, package version, and intended result.
2. Retrieve the most relevant migrated reference files.
3. Extract required inputs, assumptions, parameters, and validation checks.
4. Decide whether the task can be answered as planning guidance or needs execution.
5. Record provenance, limitations, and downstream resource dependencies.

# handoff_notes

Pass `primitive_id: general.workflow-planning.scientific_brainstorming`, source references used, package/version assumptions, input artifacts, output expectations, and unresolved validation risks to the next workflow step.

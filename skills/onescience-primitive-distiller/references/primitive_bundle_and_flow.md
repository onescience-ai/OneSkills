# Primitive Bundle and Distillation Flow

## Conclusion

A primitive uses either metadata plus a single `knowledge.md`, or the four-file form:

- `metadata.json`
- `spec.md`
- `usage.md`
- `workflow_planning.md`

Both forms support retrieval and planning. Preserve the existing shape and level-1/2 headings when updating a primitive; merge knowledge into its relevant modules.

## Bundle Layers

### 1. Core bundle

The core bundle carries the primitive identity, contract, usage surface, and workflow guidance.

### 2. Knowledge layer

Optional `references/` files extend the primitive with read-only source guidance, examples, migration notes, or upstream explanations.

For the extended metadata form, register every copied reference in `metadata.json.knowledge_assets` with:

- relative path
- title
- purpose
- source locator
- SHA-256
- media type

Canonical nine-field cards keep necessary guidance and source citations in the body; they do not gain extension fields to attach references.

### 3. Execution layer

`scripts/` and other runnable assets are optional.

They may only be promoted when the source path, license, dependency surface, side effects, and hashes are reviewed and the primitive explicitly declares an execution asset policy.

### 4. Source payload layer

`source_payload/` is an optional preservation layer for scripts, templates, and static files copied from a source skill.

These files are indexed in `metadata.json.source_payloads` with relative path, source locator, SHA-256, media type, and `execution_status: not_whitelisted`. They preserve migration material for future executor work, but they are inert by default and must not be run, imported, or returned as `execution_assets`.

Promoting any source payload into `scripts/` or an execution whitelist requires a separate review of inputs, outputs, dependencies, side effects, and validation checks.

### 5. Consumer dependency layer

When another primitive depends on the distilled capability, record it through:

- `primitive_dependencies`
- `provider`
- `provenance`
- `contracts`

These are existing extension fields, not additions to canonical nine-field metadata. Canonical cards express supported dependencies with resolvable tags. Both forms preserve provenance without a permanent bridge skill.

## Distillation Flow

1. Inventory the source skill or third-party capability.
2. Classify the target shape: merge into a primitive, use an independent resource, adapt an existing expert, or propose a missing expert/executor responsibility.
3. Distill the source knowledge into the core bundle.
4. Follow the target metadata contract: keep existing provider/provenance fields; canonical nine-field cards record source tags and body provenance without extra fields.
5. Decide whether references or execution assets should be copied.
6. Optionally preserve source scripts/templates as inert `source_payloads` when the next migration step needs them.
7. Connect consumers that already depend on the capability.
8. Return a result that records what was created, what was withheld, and what still needs review.

## Orchestra 固定提交盘点

使用 `scripts/build_orchestra_ledger.py --source-root <checkout> --output <ledger.json>`，以 Git 树核对固定提交中的源路径及本地落点证据。用 `implemented`、`partial`、`pending`、`deferred` 记录状态，同名命中本身只作为候选。

## Decision Rules

- `resource_only`: default for documentation, planning knowledge, workflows, databases, datasets, output formats, and unstable code.
- `resource_with_execution_assets`: only when runnable assets are necessary and can be safely whitelisted.
- Independent knowledge collections may use a resource skill, including planning knowledge.
- `propose_executor`: reuse an existing executor first; propose a new one only for a distinct execution gap with stable inputs, outputs and validation.
- `propose_expert`: adapt overlapping task-planning responsibilities into existing experts first; propose a new expert only for the remaining independent planning responsibility.
- `split`: when one source skill mixes tools, databases, workflows, output formats, or multiple task chains.

## Practical Rule

If a source skill can be answered fully with retrieval and planning, keep it at the core bundle plus references.

If it requires deterministic runnable behavior, promote only the reviewed execution assets.

If it contains multiple distinct responsibilities, split it into multiple primitives.

## Example Shape

```text
skills/onescience-primitives/assets/<domain>/<category>/<primitive_name>/
  metadata.json
  spec.md
  usage.md
  workflow_planning.md
  references/          # optional
  source_payload/      # optional, inert source scripts/templates for review
  scripts/             # optional, only after review
```

The bundle is therefore a layered primitive, not a fixed four-file ceiling.

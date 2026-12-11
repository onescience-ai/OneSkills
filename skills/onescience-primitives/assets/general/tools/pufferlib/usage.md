# typical_workflow

1. Match the task to `general.tools.pufferlib` by domain, package, workflow, or artifact type.
2. Retrieve the summary content first and inspect `knowledge_assets` when detailed guidance is needed.
3. Bind PufferLib/PuffeRL versions, environment, vectorization, policy and restore interfaces; do not mix native 5.x and older adapter paths.
4. Hand off computation to a reviewed executor, notebook, or future execution asset.
5. Preserve environment steps, worker configuration, normalization state and checkpoints required by the promised recovery semantics.

# source_usage_signals

- W&B credential: named environment variable WANDB_API_KEY.
- Neptune credential: named environment variable NEPTUNE_API_TOKEN.
- Never put values in arguments/config/logs.
- Sanitize config keys before logging.
- Keep source/model upload off unless explicitly approved.
- scripts/env_template.py — deterministic synthetic Gymnasium-style template.

# migrated_knowledge

Use `content_request: "参考资料"` to retrieve the indexed source references. Use `content_request: "完整参考资料"` only when detailed source text is needed.

This primitive does not expose execution assets yet. Source scripts remain candidates and must pass allowlist, hash, dependency, and side-effect review before promotion.

If `metadata.json.source_payloads` is present, treat those files as preserved migration material only. They can inform future executor design, but they must not be run or imported until promoted through an explicit execution-asset whitelist.

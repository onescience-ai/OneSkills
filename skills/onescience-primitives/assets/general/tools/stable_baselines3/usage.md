# typical_workflow

1. Match the task to `general.tools.stable_baselines3` by domain, package, workflow, or artifact type.
2. Retrieve the summary content first and inspect `knowledge_assets` when detailed guidance is needed.
3. Bind task-specific inputs, versions, and provenance before choosing an execution route.
4. Reuse native learn, callbacks and save/load for training; distinguish environment transitions from gradient updates.
5. Preserve the state required for the agreed resume semantics and evaluate on independent scenarios/seeds, keeping terminated and truncated distinct.

# source_usage_signals

- [RL Baselines3 Zoo](https://github.com/DLR-RM/rl-baselines3-zoo): pre-trained agents, hyperparameters, training scripts
- [SBX](https://github.com/araffin/sbx): SB3 + JAX implementations for users who prefer JAX over PyTorch
- total_timesteps is a lower bound; actual training may exceed this due to batch collection
- Use model.load() as a static method, not on an existing instance
- The replay buffer is NOT saved with the model; save/load it separately when required, along with VecNormalize, schedule and environment configuration.
- PPO/A2C: General-purpose, supports all action space types, good for multiprocessing

# migrated_knowledge

Use `content_request: "参考资料"` to retrieve the indexed source references. Use `content_request: "完整参考资料"` only when detailed source text is needed.

This primitive does not expose execution assets yet. Source scripts remain candidates and must pass allowlist, hash, dependency, and side-effect review before promotion.

If `metadata.json.source_payloads` is present, treat those files as preserved migration material only. They can inform future executor design, but they must not be run or imported until promoted through an explicit execution-asset whitelist.

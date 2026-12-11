# typical_workflow

1. Match the task to `matchem.tools.molfeat` by domain, package, workflow, or artifact type.
2. Retrieve the summary content first and inspect `knowledge_assets` when detailed guidance is needed.
3. Bind the featurizer, fingerprint/embedding configuration and version to the ordered input molecules and failure mask.
4. Hand off computation to a reviewed executor, notebook, or future execution asset.
5. Reuse the same feature definition across training and inference; pretrained embeddings alone do not establish that the target model was fine-tuned.

# source_usage_signals

- Molecular machine learning: Building QSAR/QSPR models, property prediction
- Virtual screening: Ranking compound libraries for biological activity
- Similarity searching: Finding structurally similar molecules
- Chemical space analysis: Clustering, visualization, dimensionality reduction
- Deep learning: Training neural networks on molecular data
- Featurization pipelines: Converting SMILES to ML-ready representations

# migrated_knowledge

Use `content_request: "参考资料"` to retrieve the indexed source references. Use `content_request: "完整参考资料"` only when detailed source text is needed.

This primitive does not expose execution assets yet. Source scripts remain candidates and must pass allowlist, hash, dependency, and side-effect review before promotion.

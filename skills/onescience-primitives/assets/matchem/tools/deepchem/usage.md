# typical_workflow

1. Match the task to `matchem.tools.deepchem` by domain, package, workflow, or artifact type.
2. Retrieve the summary content first and inspect `knowledge_assets` when detailed guidance is needed.
3. Match the DeepChem model to its featurizer and edge features; preserve Dataset.w for missing labels and fitted transformer state.
4. Hand off computation to a reviewed executor, notebook, or future execution asset.
5. Preserve scaffold/group/time split IDs and evaluate in original label units; report undefined AUC rather than silently replacing it with zero.

# source_usage_signals

- Loading and processing molecular data (SMILES strings, SDF files, protein sequences)
- Predicting molecular properties (solubility, toxicity, binding affinity, ADMET properties)
- Training models on chemical/biological datasets
- Using MoleculeNet benchmark datasets (Tox21, BBBP, Delaney, etc.)
- Converting molecules to ML-ready features (fingerprints, graph representations, descriptors)
- Implementing graph neural networks for molecules (GCN, GAT, MPNN, AttentiveFP)

# migrated_knowledge

Use `content_request: "参考资料"` to retrieve the indexed source references. Use `content_request: "完整参考资料"` only when detailed source text is needed.

This primitive does not expose execution assets yet. Source scripts remain candidates and must pass allowlist, hash, dependency, and side-effect review before promotion.

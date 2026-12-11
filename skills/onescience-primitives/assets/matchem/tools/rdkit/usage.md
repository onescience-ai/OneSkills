# typical_workflow

1. Match the task to `matchem.tools.rdkit` by domain, package, workflow, or artifact type.
2. Retrieve the summary content first and inspect `knowledge_assets` when detailed guidance is needed.
3. Fix standardization, atom/bond/chirality features, fingerprint or graph/3D representations and their versions for molecular training.
4. Hand off computation to a reviewed executor, notebook, or future execution asset.
5. Preserve invalid-molecule row mappings, deduplication, label units and split identities so feature conversion remains traceable.

# source_usage_signals

- api_reference.md - Comprehensive listing of RDKit modules, functions, and classes organized by functionality
- descriptors_reference.md - Complete list of available molecular descriptors with descriptions
- smarts_patterns.md - Common SMARTS patterns for functional groups and structural features
- molecular_properties.py - Calculate comprehensive molecular properties and descriptors
- similarity_search.py - Perform fingerprint-based similarity screening
- substructure_filter.py - Filter molecules by substructure patterns

# migrated_knowledge

Use `content_request: "参考资料"` to retrieve the indexed source references. Use `content_request: "完整参考资料"` only when detailed source text is needed.

This primitive does not expose execution assets yet. Source scripts remain candidates and must pass allowlist, hash, dependency, and side-effect review before promotion.

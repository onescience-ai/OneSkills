# typical_workflow

1. Match the task to `bio.datapipes.genomic_coordinates` by domain, package, workflow, or artifact type.
2. Retrieve the summary content first and inspect `knowledge_assets` when detailed guidance is needed.
3. Bind the reference assembly, contig names, 0/1-based convention, interval endpoints and variant normalization before joining training inputs to labels.
4. Hand off computation to a reviewed executor, notebook, or future execution asset.
5. Return coordinate and label checks with provenance; retain liftover failures and REF mismatches instead of hiding them with shifts or clipping.

# source_usage_signals

- references/format-conventions.md — every format's convention, with per-format
- references/variant-representation.md — VCF allele conventions, the
- references/reference-builds.md — build signatures, GRCh37 vs hg19, ALT
- references/transcript-coordinates.md — genomic ↔ transcript ↔ CDS ↔ protein,

# migrated_knowledge

Use `content_request: "参考资料"` to retrieve the indexed source references. Use `content_request: "完整参考资料"` only when detailed source text is needed.

This primitive does not expose execution assets yet. Source scripts remain candidates and must pass allowlist, hash, dependency, and side-effect review before promotion.

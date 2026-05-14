# PR Text (Copy/Paste Ready)

## PR #1

### Title
analysis: extension tag reconciliation report

### Description
## Summary
This PR adds a zero-risk analysis package for extension tag reconciliation between `riscv-opcodes` and the landscape catalog.

## What was added
- `analysis/TAG_RECONCILIATION_REPORT.md`
- `analysis/results.json`
- `analysis/README.md`

## Key numbers (real run)
- Total opcode tags analyzed: **114**
- Total catalog extensions: **220**
- Fully reconciled (>=0.95): **98**
- Needs manual review (0.7-0.95): **8**
- Unmatched (<0.7): **8**
- Projected mapped extensions after applying high-confidence mappings: **83/220**

## Risk
No product code changes. Analysis-only PR.

## Link
https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr1-tag-reconciliation-analysis?expand=1

---

## PR #2

### Title
feat: add canonical tag normalizer for automated sync

### Description
## Summary
Implements production tag normalization to bridge naming differences between `riscv-opcodes`, catalog IDs, and manual references.

## What was added
- `scripts/lib/tag_normalizer.mjs`
- `scripts/lib/tests/tag_normalizer.test.mjs`
- `scripts/sync_instructions.mjs` (`--use-normalizer`)
- README and npm script updates

## Behavior
- Strips `rv_`, `rv32_`, `rv64_`, `rv128_`
- Lowercase canonical normalization
- `G` expansion to `I/M/A/F/D/Zicsr/Zifencei`
- Manual overrides for known mismatches

## Validation
- Deterministic local test runner passes
- Dry-run sync with normalizer produces reconciliation diagnostics

## Link
https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr2-add-tag-normalizer?expand=1

---

## PR #3

### Title
feat: add automated coverage reporting to sync workflow

### Description
## Summary
Adds first-class coverage reporting to sync workflow and CI.

## What was added
- `scripts/lib/coverage_reporter.mjs`
- `scripts/lib/tests/coverage_reporter.test.mjs`
- `scripts/sync_instructions.mjs` (`--coverage-report`)
- `.github/workflows/coverage.yml`
- README and npm script updates

## Real output impact
- Category and group coverage tables
- Explicit unmapped extension list
- Actionable prioritization for supervisor/vector gaps

## Link
https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr3-add-coverage-reporting?expand=1

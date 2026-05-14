# Mentorship Submission Summary

## Repositories and Branches

- Landscape repo: `C:/tmp/riscv-landscape`
- ISA manual repo: `C:/tmp/riscv-isa-manual`
- Active PR branches are available on `origin`:
  - `origin/pr1-tag-reconciliation-analysis`
  - `origin/pr2-add-tag-normalizer`
  - `origin/pr3-add-coverage-reporting`

## PR Breakdown

### PR #1: `pr1-tag-reconciliation-analysis`

- Commit: `a6815ec`
- Message: `analysis: extension tag reconciliation report`
- Files:
  - `analysis/README.md`
  - `analysis/TAG_RECONCILIATION_REPORT.md`
  - `analysis/results.json`

- Suggested PR Description:

```markdown
analysis: extension tag reconciliation report

This commit adds a comprehensive analysis of extension tag mismatches between riscv-opcodes and the landscape catalog.

- Identifies reconcilable tags via semantic normalization

- Provides confidence-scored fuzzy matching results

- Includes machine-readable results.json for tooling integration

No code changes --- research-only PR to validate approach before implementation.

Related to the mentorship goal of unblocking automated sync.
```

### PR #2: `pr2-add-tag-normalizer`

- Commit: `cdd0173`
- Message: `feat: add canonical tag normalizer for automated sync`
- Files:
  - `README.md`
  - `package.json`
  - `scripts/lib/tag_normalizer.mjs`
  - `scripts/lib/tests/tag_normalizer.test.mjs`
  - `scripts/sync_instructions.mjs`

- Suggested PR Description:

```markdown
feat: add canonical tag normalizer for automated sync

Implements semantic tag normalization to unblock automated sync between riscv-opcodes and the landscape catalog.

- Adds scripts/lib/tag_normalizer.mjs with full JSDoc documentation

- Supports rv_/rv32_/rv64_ prefix stripping, lowercase normalization

- Handles G expansion (I+M+A+F+D+Zicsr+Zifencei)

- Includes comprehensive test suite

- Adds --use-normalizer flag to sync script (opt-in)

- Documents normalization rules in README

Based on analysis from PR #1.
```

### PR #3: `pr3-add-coverage-reporting`

- Commit: `7148379`
- Message: `feat: add automated coverage reporting to sync workflow`
- Files:
  - `.github/workflows/coverage.yml`
  - `README.md`
  - `package.json`
  - `scripts/lib/coverage_reporter.mjs`
  - `scripts/lib/tests/coverage_reporter.test.mjs`
  - `scripts/sync_instructions.mjs`

- Suggested PR Description:

```markdown
feat: add automated coverage reporting to sync workflow

Adds machine-readable coverage reports to identify mapping gaps.

- scripts/lib/coverage_reporter.mjs generates per-group statistics

- Supports supervisor, vector, vector-crypto, bit-manipulation categories

- Identifies unmapped extensions with specific gap breakdowns

- GitHub Action runs coverage check on every PR

- Adds --coverage-report flag to sync script

Example output includes category coverage tables for prioritization.
```

## Compare Links (paste into application)

Replace `YOUR_GITHUB_USERNAME` with your fork owner:

- PR #1: `https://github.com/rpsene/riscv-extensions-landscape/compare/main...YOUR_GITHUB_USERNAME:pr1-tag-reconciliation-analysis?expand=1`
- PR #2: `https://github.com/rpsene/riscv-extensions-landscape/compare/main...YOUR_GITHUB_USERNAME:pr2-add-tag-normalizer?expand=1`
- PR #3: `https://github.com/rpsene/riscv-extensions-landscape/compare/main...YOUR_GITHUB_USERNAME:pr3-add-coverage-reporting?expand=1`

## Coding Challenge Artifacts

All generated under `riscv-explorer/`:

- `sample_output.txt` (real Tier 1/2/3 CLI output)
- `coverage_report.md` (real run against upstream data)
- `results.json` (real machine-readable analysis output)
- `overlap_graph.png` (rendered graph artifact)
- `README.md` (final polished narrative + findings)
- `SUMMARY.md` (this file)

## Verification Snapshot

- Tier-2 scanner noise reduced: manual-only dropped from **494** to **95** unmatched extension-like tokens.
- Test suite status: **45 passed**.
- Coverage status: **100%** (`pytest tests/ --cov=riscv_explorer --cov-report=term-missing`).

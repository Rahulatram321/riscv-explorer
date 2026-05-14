# Cover Letter

Dear RISC-V Mentorship Selection Committee,

I am submitting my work for **Mapping the RISC-V Extensions Landscape**. I focused on the three core project risks from the mentorship brief: tag mismatch reconciliation, missing mapping coverage visibility, and production-grade tooling quality.

## What I built

I delivered three focused PRs plus a complete coding-challenge toolkit (`riscv-explorer`) with test coverage above 90%.

### PR #1: Tag Reconciliation Analysis
- Built a reproducible reconciliation pipeline and generated machine-readable analysis.
- Real results from the upstream snapshot:
  - Total opcode tags analyzed: **114**
  - Fully reconciled: **98**
  - Needs manual review: **8**
  - Unmatched: **8**

### PR #2: Canonical Tag Normalizer
- Implemented normalization module and sync integration (`--use-normalizer`).
- Supports ISA naming conventions and explicit overrides.

### PR #3: Automated Coverage Reporting
- Implemented `--coverage-report` generation and CI workflow.
- Real coverage output from full analysis:
  - Total catalog extensions: **220**
  - Fully mapped: **65**
  - Partially mapped: **6**
  - Unmapped: **149**

## Coding challenge quality
- `pytest` result: **27 passed**
- Coverage: **93%**
- Delivered artifacts: `results.json`, `coverage_report.md`, `overlap_graph.png`, and real CLI output log.

## PR links
- PR #1: https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr1-tag-reconciliation-analysis?expand=1
- PR #2: https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr2-add-tag-normalizer?expand=1
- PR #3: https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr3-add-coverage-reporting?expand=1

Thank you for reviewing my submission. I would be excited to contribute this work in the mentorship and continue improving automated sync coverage for the RISC-V ecosystem.

Sincerely,

Rahul Atram

# Submission Checklist

## Account and repo links

- [x] GitHub fork exists: https://github.com/Rahulatram321/riscv-extensions-landscape
- [ ] Challenge repo exists: https://github.com/Rahulatram321/riscv-explorer (not found yet - create this repo)
- [x] PR #1 branch pushed
- [x] PR #2 branch pushed
- [x] PR #3 branch pushed

## Pull requests

- [ ] PR #1 created and described
  - Link: https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr1-tag-reconciliation-analysis?expand=1
- [ ] PR #2 created and described
  - Link: https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr2-add-tag-normalizer?expand=1
- [ ] PR #3 created and described
  - Link: https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr3-add-coverage-reporting?expand=1

## Coding challenge artifacts

- [x] Source package: `riscv-explorer/riscv_explorer/`
- [x] Tests: `riscv-explorer/tests/`
- [x] Coverage report markdown: `riscv-explorer/coverage_report.md`
- [x] JSON analysis output: `riscv-explorer/results.json`
- [x] Graph image: `riscv-explorer/overlap_graph.png`
- [x] Real terminal logs: `riscv-explorer/sample_output.txt`
- [x] Final README: `riscv-explorer/README.md`
- [x] PR text pack: `riscv-explorer/submission/PR_TEXT.md`
- [x] Cover letter: `riscv-explorer/submission/COVER_LETTER.md`

## Quality gates

- [x] `pytest tests/ --cov=riscv_explorer` passes
- [x] Coverage > 90% (current: 100%)
- [x] 45 tests passing

## Portal upload bundle

- [ ] Resume uploaded
- [ ] Cover letter uploaded
- [ ] Coding challenge repo link submitted
- [ ] PR links submitted
- [ ] All required tasks show "Complete" in portal

## Current verification notes

- Verified: `https://github.com/Rahulatram321/riscv-extensions-landscape` exists and exposes `main`.
- Verified: `origin/pr1-tag-reconciliation-analysis`, `origin/pr2-add-tag-normalizer`, and `origin/pr3-add-coverage-reporting` exist on remote.

## Local branch status snapshot

```text
main                            a657c5d [origin/main] Add PROPOSAL.md
  pr1-tag-reconciliation-analysis a6815ec analysis: extension tag reconciliation report
  pr2-add-tag-normalizer          cdd0173 feat: add canonical tag normalizer for automated sync
* pr3-add-coverage-reporting      7148379 feat: add automated coverage reporting to sync workflow
```

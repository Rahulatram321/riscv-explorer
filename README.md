# RISC-V Explorer

Production-grade Python toolkit for the RISC-V Extensions Landscape mentorship coding challenge.

## Problem Statement

The landscape catalog has 220 extensions, but mapping and synchronization gaps remain:

1. Extension tag mismatches between `riscv-opcodes` and catalog naming.
2. Large unmapped extension surface, especially supervisor and vector families.
3. Missing automated coverage reporting in the sync workflow.

## What This Does

- Tier 1: Parses `instr_dict.json`, groups by extension tags, detects multi-extension instructions.
- Tier 2: Scans `riscv-isa-manual/src`, reconciles names with normalization + fuzzy matching.
- Tier 3: Computes mapping coverage and builds overlap graph artifacts.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python -m riscv_explorer --instr-dict ../src/instr_dict.json --tier1
python -m riscv_explorer --instr-dict ../src/instr_dict.json --isa-manual /path/to/riscv-isa-manual/src --tier2
python -m riscv_explorer --instr-dict ../src/instr_dict.json --isa-manual /path/to/riscv-isa-manual/src --extensions ../src/riscv_extensions.json --full-analysis --graph-output overlap_graph.png --report coverage_report.md --json-output results.json
```

## Real Output (from this submission run)

Full logs: [`sample_output.txt`](./sample_output.txt)

Tier 1 excerpt:

```text
TIER 1: INSTRUCTION SET PARSING SUMMARY
Extension Tag | Instructions | Example Mnemonic
rv32_c            | 1           | C.JAL
rv64_zba          | 5           | ADD.UW
rv_v              | 627         | VAADD.VV
```

Tier 2 summary:

```text
MATCHED EXTENSIONS (76)
IN JSON ONLY (38)
IN MANUAL ONLY (95)
SUMMARY: 76 matched, 38 in JSON only, 95 in manual only
```

Full-analysis coverage summary:

```json
{
  "total_extensions": 220,
  "fully_mapped": 65,
  "partially_mapped": 6,
  "unmapped": 149
}
```

## Findings

- 149 extensions remain unmapped in this upstream snapshot (67.7% gap).
- Supervisor groups are at 0% mapped: `s_mem`, `s_trap`, `s_interrupt`.
- Tier-2 signal quality improved significantly after extension-token filtering (manual-only dropped from 494 noisy tokens to 95 relevant unmatched tokens).
- PR #1 reconciliation analysis found:
  - 114 opcode tags analyzed
  - 98 high-confidence reconciliations
  - 8 review-needed tags
  - 8 unmatched tags

## PR Contributions

Use your fork username in these links:

- PR #1: `https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr1-tag-reconciliation-analysis?expand=1`
- PR #2: `https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr2-add-tag-normalizer?expand=1`
- PR #3: `https://github.com/Rahulatram321/riscv-extensions-landscape/compare/main...Rahulatram321:pr3-add-coverage-reporting?expand=1`

Copy-ready PR descriptions: [`submission/PR_TEXT.md`](./submission/PR_TEXT.md)

## Overlap Graph Screenshot

![Extension Overlap Graph](./overlap_graph.png)

## Artifacts

- Coverage report: [`coverage_report.md`](./coverage_report.md)
- JSON results: [`results.json`](./results.json)
- Submission summary: [`SUMMARY.md`](./SUMMARY.md)
- Cover letter: [`submission/COVER_LETTER.md`](./submission/COVER_LETTER.md)
- Checklist: [`submission/SUBMISSION_CHECKLIST.md`](./submission/SUBMISSION_CHECKLIST.md)

## Tests

```bash
pytest tests/ --cov=riscv_explorer --cov-report=term-missing
```

Current result: 45 passed, 100% coverage.

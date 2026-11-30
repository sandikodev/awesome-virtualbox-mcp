# Verdict (heuristic, not a benchmark)

The scores below are **approximations** to help with selection, not laboratory measurements. Tolerance ±5 points. Weights: Activity 25 · Coverage 25 · Verified 20 · Safety 15 · Portability 10 · Docs 5.

| Server | Act | Cov | Ver | Safe | Port | Docs | Total | Class |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| chryaner/mcp-virtualbox | 22 | 22 | 20 | 8 | 9 | 5 | **86** | A |
| sandraschi/virtualization-mcp | 25 | 21 | 16 | 8 | 8 | 5 | **83** | A |
| Rishaad-AWN/mcp-virtualbox | 12 | 25 | 10 | 13 | 10 | 5 | **75** | B |
| danielharderpi-png/mcp-virtualbox | 14 | 18 | 12 | 15 | 8 | 4 | **71** | B |
| nonoskygt/TCLLM | 18 | 23 | 12 | 7 | 4 | 3 | **67** | B |
| mb85/mcp-virtualbox | 6 | 20 | 10 | 13 | 10 | 4 | **63** | C |
| bryanjbelanger/desktop-hypervisor-mcp | 5 | 12 | 12 | 8 | 10 | 5 | **52** | C |
| axcel-blade/VirtualBox-MCP | 10 | 12 | 6 | 6 | 7 | 2 | **43** | C |
| carterlasalle/system_information_mcp | 8 | 3 | 6 | 15 | 8 | 3 | **43** | C |
| fajaryoedha/vbox-mcp | 8 | 14 | 6 | 6 | 5 | 3 | **42** | C |
| usemanusai/Virtualbox-mcp-server | 4 | 14 | 6 | 6 | 6 | 4 | **40** | C |

## How to read this

- **A** — suitable as the default for most users.
- **B** — strong in one dimension, but with clear trade-offs.
- **C** — still usable for narrow needs; check the known blind spots first.

Three conclusions that are most often misunderstood:

1. **Most active ≠ most complete.** `sandraschi` wins on activity, `Rishaad-AWN` wins on tool count.
2. **Most tools ≠ best verified.** `chryaner` wins on verified via e2e CI and manual Windows testing.
3. **Safest ≠ most popular.** `danielharderpi-png` wins on safety thanks to annotations + credential redaction, but has 0 stars.

Update these scores when the `refresh.yml` workflow changes metrics. Include a date with every change.

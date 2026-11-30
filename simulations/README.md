# Steering simulation evidence

Status: **generated on 2026-11-30** from the committed data snapshot using the real MCP stdio transport.

This directory keeps the small, inspectable outputs from the 100-case validation run. The full timestamped JSON-RPC transcript is intentionally kept outside git because it is large (about 2.8 MB):

- local raw evidence: `/tmp/opencode/steering-sim/simulation-results.ndjson`
- regenerate everything: `node scripts/simulate_steering.mjs`
- override the output directory: `SIM_OUTPUT_DIR=/path/to/dir node scripts/simulate_steering.mjs`

| File | Purpose |
|---|---|
| `simulation-summary.md` | Route counts, top-repository distribution, gate-hit frequency, blocked reasons, validation results |
| `simulation-records.txt` | One line per case showing route, top pick, score, passed/rejected counts, gate hits, assumptions, tool calls |
| `simulation-baseline.json` | Deterministic hash of profile → decision for all 100 cases; use it to diff future rule or data changes |

## How to compare a future run

Keep the current baseline, rerun the harness, then compare the new `simulation-baseline.json` against it. Each case carries `profileHash`, `decisionHash`, `route`, and `top`. A changed `decisionHash` with an unchanged `profileHash` means a rule or data edit changed that decision.

## Known limitation

`sim-008` (`iso_install` with a 10-tool budget) selects `sandraschi/virtualization-mcp` at `0.488` because it has a screen feature but no mouse or keyboard. Under a tight budget the servers with a full vision loop are gated out. This is a visible soft-scoring weakness, not a hidden assumption: the low score and the `why` reasons are in the raw response. Treat low-fit `auto` results as needing the documented smoke test before use.

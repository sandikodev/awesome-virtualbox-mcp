# 100-case simulation plan and results

Status: **implemented and executed on 2026-11-30**. Reproduction: `node scripts/simulate_steering.mjs`. Evidence is in [`simulations/`](../simulations/).

## Goal

Prove that the steering layer selects the right MCP for a wide range of real profiles, and produce inspectable logs so no result is accepted without evidence. "Which MCP gets hit" means the top recommended repository returned by `recommend_for_client`, or `BLOCKED` with the gate reason when the route is not `auto` or no candidate survives.

## Harness design

`scripts/simulate_steering.mjs`:

1. Spawns `mcp/dist/index.js` over real stdio JSON-RPC.
2. Runs 100 stratified profiles, twice each.
3. For each profile, calls `assess_environment`, then `recommend_for_client` with `topK: 3`.
4. Logs every request and response with timestamps to NDJSON.
5. Produces a summary report and a baseline file for future diffs.

Calls go through the MCP protocol, not through direct function imports, so the evidence covers the same path an agent uses. The run performed 400 tool calls and negotiated protocol `2025-11-25`.

## Coverage (100 cases)

| Group | Cases | Variation |
|---|---:|---|
| Workflow classes | 54 | 9 classes (`lifecycle`, `iso_install`, `gui_automation`, `serial`, `forensics`, `vagrant`, `inventory`, `multi_hypervisor`, `browser_orchestration`) × 6 variations: default, 10-tool budget, e2e required, credentials prohibited, Linux host, Vagrant guest |
| Client and protocol matrix | 16 | 8 documented clients × 2 protocol revisions (`2026-07-28`, `1.0`) |
| Incomplete profiles | 10 | One required field removed → expected `needs_input` |
| Partially confirmed profiles | 10 | Required fields present, one auto-required optional field removed → expected `review` |
| Edge gates | 10 | Linux host, Vagrant mismatch, tight budget, read-only required, e2e required, `vboxwebsrv` denied, four storage-expansion situations |

The storage-expansion cases follow [`docs/runbooks/disk-expansion.md`](runbooks/disk-expansion.md). They validated the new `disk_resize` task class and its conditional required fields.

## Per-case record

```text
sim-097 | group=edge_gate | taskClass=disk_resize | route=auto | top=chryaner/mcp-virtualbox
        | score=0.764 | passed=3 rejected=8 | gates_hit=13 | assumptions=0
        | tool_calls=assess_environment,recommend_for_client
```

Each NDJSON line contains the full profile, the full structured response, the tool names called, and a deterministic hash of profile plus decision.

## Outputs

| File | Purpose |
|---|---|
| `/tmp/opencode/steering-sim/simulation-results.ndjson` | Raw timestamped request/response evidence |
| `simulations/simulation-records.txt` | One-line record per case |
| `simulations/simulation-summary.md` | Distribution tables: route counts, top-repo counts, gate-hit frequency, blocked reasons |
| `simulations/simulation-baseline.json` | Hashes of profile → decision, so a later run can diff and show exactly which profiles changed after a rule or data edit |
| `simulations/README.md` | Reproduction and comparison instructions |

## Validation assertions

All five passed:

- No `auto` route from an incomplete required profile.
- No assumptions in the structured output when route is `auto`.
- Every returned recommendation passed all hard gates.
- Every rejected server listed at least one gate ID and reason.
- Two identical runs produced identical decision hashes: **100/100 deterministic**.

## Observed results

| Metric | Result |
|---|---|
| Routes | `auto` 80, `needs_input` 10, `review` 10 |
| Top pick | `chryaner/mcp-virtualbox` 37, `BLOCKED` 33, `sandraschi/virtualization-mcp` 10, `carterlasalle/system_information_mcp` 6, `usemanusai/Virtualbox-mcp-server` 5, `danielharderpi-png/mcp-virtualbox` 4, `nonoskygt/TCLLM` 3, `axcel-blade/VirtualBox-MCP` 1, `Rishaad-AWN/mcp-virtualbox` 1 |
| Blocked reasons | 13 `all_candidates_gated`, 10 `needs_input`, 10 `review` |
| Most frequent gate | `workflow_fit` 402, `token_budget` 213, `required_evidence` 110, `host_os` 80, `vagrant_requirement` 73, `protocol_revision` 72 |

Storage-expansion cases: `sim-097` selected `chryaner/mcp-virtualbox` at `0.764`; `sim-098` selected `axcel-blade/VirtualBox-MCP` at `0.55` for a Linux guest with a 20-tool budget; `sim-099` selected `chryaner/mcp-virtualbox` at `0.764` under an e2e requirement. None installed anything or ran a VM command.

## Defect found and fixed

The first run recommended `carterlasalle/system_information_mcp` — an inventory-only server with no control features — for `serial`, `vagrant`, and `browser_orchestration` under a 10-tool budget. The root cause was that a candidate with **zero** workflow fit could still win on other soft signals. A new `workflow_fit` hard gate now disqualifies zero-fit candidates, with a regression test. Rerunning the same 100 cases changed 13 results from a weak recommendation to `BLOCKED`.

## Known limitation

`sim-008` (`iso_install` with a 10-tool budget) selects `sandraschi/virtualization-mcp` at `0.488` because it has a screen feature but no mouse or keyboard, while full vision-loop servers exceed the budget. This is a visible soft-scoring weakness, not a hidden assumption: the score and `why` reasons are in the raw response. Treat low-fit `auto` results as needing the documented smoke test before use.

## Limitations

This validates **selection**, not execution of the selected MCP against a real VM. It does not install anything, does not invoke `VBoxManage`, and does not use guest credentials. Actual execution belongs to the consent-gated provisioning layer in [`docs/architecture.md`](architecture.md).

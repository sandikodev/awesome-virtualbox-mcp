# 100-case simulation plan

Status: **planned and approved; not yet implemented**. This document records the agreed validation design so the harness can be built without re-deriving the requirements.

## Goal

Prove that the steering layer selects the right MCP for a wide range of real profiles, and produce inspectable logs so no result is accepted without evidence. "Which MCP gets hit" means the top recommended repository returned by `recommend_for_client`, or `BLOCKED` with the gate reason when the route is not `auto`.

## Harness design

A script (`scripts/simulate_steering.mjs`, to be created) will:

1. Spawn `mcp/dist/index.js` over real stdio JSON-RPC.
2. Run 100 stratified profiles.
3. For each profile, call `assess_environment`, then `recommend_for_client`.
4. Log every request and response with timestamps to NDJSON.
5. Produce a summary report and a baseline file for future diffs.

Calls go through the MCP protocol, not through direct function imports, so the evidence covers the same path an agent uses.

## Coverage (100 cases)

| Group | Cases | Variation |
|---|---:|---|
| Workflow classes | 54 | 9 classes (`lifecycle`, `iso_install`, `gui_automation`, `serial`, `forensics`, `vagrant`, `inventory`, `multi_hypervisor`, `browser_orchestration`) × 6 variations each: token budget, e2e requirement, credential policy, host OS, guest mode, client |
| Client and protocol matrix | 16 | 8 documented clients × 2 protocol revisions (`2026-07-28`, `1.0`) |
| Incomplete profiles | 10 | One or more required fields missing → expected `needs_input` |
| Partially confirmed profiles | 10 | Required fields present, optional gate facts missing → expected `review` |
| Edge gates | 10 | Linux host, Vagrant VM, tight token budget, read-only required, e2e required, `vboxwebsrv` denied, snapshot-related constraints, and storage-expansion scenarios |

The storage-expansion cases follow [`docs/runbooks/disk-expansion.md`](runbooks/disk-expansion.md). They will expose the current gap: `taskClass` has no `disk_resize` value yet, so those profiles currently fall into a generic match. Adding that class is part of the implementation work.

## Per-case record

```text
sim-001 | taskClass=gui_automation | route=auto | top=chryaner/mcp-virtualbox
        | score=0.764 | passed=1 rejected=10 | gates_hit=required_evidence(9)
        | assumptions=0 | tool_calls=assess_environment,recommend_for_client
```

Each NDJSON line will contain the full profile, the full structured response, the tool names called, and a deterministic hash of profile plus decision.

## Outputs

| File | Purpose |
|---|---|
| `simulation-results.ndjson` | Raw timestamped request/response evidence |
| `simulation-summary.md` | Distribution tables: route counts, top-repo counts, gate-hit frequency, blocked reasons |
| `simulation-baseline.json` | Hashes of profile → decision, so a later run can diff and show exactly which profiles changed after a rule or data edit |

## Validation assertions

- No `auto` route from an empty or incomplete required profile.
- No assumptions in the structured output when route is `auto`.
- Every returned recommendation passed all hard gates.
- Every rejected server lists at least one gate ID and reason.
- Two identical runs produce identical decision hashes.
- Results are reproducible from the committed data snapshot.

## Limitations

This validates **selection**, not execution of the selected MCP against a real VM. It does not install anything, does not invoke `VBoxManage`, and does not use guest credentials. Actual execution belongs to the consent-gated provisioning layer in [`docs/architecture.md`](architecture.md).

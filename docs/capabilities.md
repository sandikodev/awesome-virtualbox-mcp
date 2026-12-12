# Capabilities and boundaries

Status: **implemented** as of `2026-11-30`. This document records what the repository can actually do today, so that expectations stay aligned with evidence.

## What you can command today

The installable MCP server is a **read-only directory, capability mapper, and decision layer**. It never runs `VBoxManage`, stores no credentials, and changes no VM. It exposes eight tools:

| Tool | Example command in an agent | What it returns |
|---|---|---|
| `status` | "How fresh is the VirtualBox MCP index?" | Snapshot date, server count, `readOnly: true`, `invokesVBoxManage: false` |
| `list_virtualbox_mcp_servers` | "List servers with a serial console" / "show gns3 or headless options" | Filtered servers with activity metrics |
| `compare_servers` | "Compare chryaner and Rishaad-AWN on tools and read-only" | Side-by-side metric and feature matrix for 2–5 servers |
| `get_blindspots` | "What are the blind spots of TCLLM?" | Per-server or cross-ecosystem weaknesses |
| `assess_environment` | "Host Ubuntu 24.04, VBox 7.2.22, headless GNS3 lab, client Antigravity — assess" | Typed `needs_input` / `review` / `auto` route |
| `recommend_for_client` | "Recommend a server for that confirmed profile" | Ranked servers with `why`, `why_not`, evidence, and next checks |
| `map_lab_capabilities` | "Map a GNS3 or personal headless/GUI virtual lab stack across repos" | Primary + companion multi-repo capability matrix and warnings |
| `plan_provisioning` | "Generate a pinned install plan and Antigravity config for this stack" | Client config snippet (`mcpServers`/`servers`/`mcp.servers`/TOML) and exact `provision_mcp.py` CLI steps |

For real VM work — start a VM, take a screenshot, install an OS from ISO — you use the **recommended external MCP**. This server decides which one fits; it does not perform the operation.

## Expectation versus reality

| Expectation | Reality on `2026-11-30` |
|---|---|
| Find the best MCP from the internet or GitHub automatically | Live read-only discovery produces a review queue from GitHub and the MCP Registry; Glama is supported with an API key. Promotion prints a review diff but never edits the curated snapshot. |
| A Laya/Jev-style model chooses the server | A typed `choice`/`score`/`noul`/`abstain`/`route` adapter exists in local deterministic mode and optional remote mode. It reads soft signals only and cannot change hard gates. |
| Auto-install the chosen MCP and register it in the client | A consent-gated plan/apply/rollback provisioner exists. Applying requires an explicit approval token and a hash-checked plan. No plan was applied in the recorded test. |
| Use the chosen MCP on a VM | The decision layer recommends which external MCP to use. A read-only disk planner emits approval-gated steps and a contract scaffold validates them; execution is refused until a secure guest channel is selected. |

The MCP server itself remains a **map plus gatekeeper**, not an installer. The surrounding scripts form the rest of the loop, but every state-changing step is separated from the read-only decision layer.

## Does it pick the right MCP?

Conditionally yes, by design:

- Missing required profile fields → `needs_input`, zero recommendations.
- Unconfirmed gate facts → `review`, zero recommendations.
- Complete profile → `auto`, twelve hard gates first, then composite scoring: workflow fit 30%, evidence 20%, safety 20%, activity 10%, token fit 10%, portability 5%, docs 5%.

"Right" means *the best candidate that survived the hard gates under the stated constraints*, with evidence attached. It is a transparent heuristic, not a benchmark and not a guarantee. It will not invent a value or silently relax a constraint.

## Real test evidence

On `2026-11-30`, with OpenCode v2.4.3:

- 100 stratified simulations ran over the real stdio transport with 400 typed tool calls; all five validation assertions passed and decisions were deterministic in 100/100 cases. See [`docs/simulations.md`](simulations.md).
- `opencode mcp list` reported `awesome-vbox connected` alongside `windows connected`.
- A raw stdio JSON-RPC probe negotiated protocol `2025-11-25` and listed all six tools.
- An empty profile returned `needs_input` with 11 missing fields and zero recommendations.
- A confirmed Windows 11 / VBox 7.2.22 / GUI-automation profile returned `auto`, `1 of 11` servers passed, and ranked `chryaner/mcp-virtualbox` at `0.764`.
- The full timestamped transcript was saved to `/tmp/opencode/awesome-vbox-real-test.log` (local evidence file, not part of the repository).

Two defects were found by that test and fixed in commit `5fd24af`: an over-broad credential gate and an unsupported `2026-07-28` protocol pin. Both are documented in [`docs/clients/opencode.md`](clients/opencode.md).

## Agent contract

An agent using this repository must:

1. Call `assess_environment` with confirmed user facts.
2. Stop on `needs_input`, asking only for missing fields.
3. Stop on `review`, presenting assumptions for confirmation.
4. Call `recommend_for_client` only on `auto`.
5. Use the recommended external MCP for any actual VM operation, under that tool's own permissions.

See [`docs/steering.md`](steering.md) and [`data/steering.json`](../data/steering.json) for the full contract, gates, and weights.

## Supporting layers now available

| Need | Component |
|---|---|
| Inspect local VirtualBox, GNS3, display mode, and MCP clients read-only | `scripts/inspect_vbox_env.py` |
| Surface new candidates without changing the snapshot | [`docs/discovery.md`](discovery.md) |
| Print a reviewable promotion diff | [`docs/promotion.md`](promotion.md) |
| Optional typed decision model that cannot override gates | [`docs/decision-adapter.md`](decision-adapter.md) |
| Install a pinned MCP with approval and rollback | [`docs/provisioning.md`](provisioning.md) |
| Smoke-test an installed MCP and save evidence and advisory feedback | [`docs/verification.md`](verification.md) |
| Diagnose and plan disk expansion read-only | [`docs/runbooks/disk-expansion.md`](runbooks/disk-expansion.md) |
| Validate approval-bound operation contracts without executing them | [`docs/guest-operations.md`](guest-operations.md) |

Validation results are in [`docs/simulations.md`](simulations.md). The full layer map and remaining guest-execution gap are in [`docs/architecture.md`](architecture.md).

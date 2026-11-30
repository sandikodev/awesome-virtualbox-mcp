# Architecture and roadmap

Status: **layers 1–4 implemented; layer 5 has read-only diagnosis, planning, and a contract scaffold, but no guest mutation**. This document records the architecture for turning `awesome-virtualbox-mcp` from a read-only index into the decision core of a larger agentic workflow. It is based on the design discussion of `2026-11-30`.

## Goal

An operator should be able to describe a real problem in natural language — for example, "I added disk space but LiberNT still shows the old size" — and have an agent:

1. confirm the environment facts,
2. discover or select the right MCP for the task,
3. run read-only diagnostics,
4. propose a plan with evidence and explicit approval points,
5. execute only the approved steps,
6. verify the result and record evidence.

Steps 1–4 and 6 are implemented, including a reviewable promotion diff and advisory verification feedback. Step 5 is deliberately split: host provisioning is available behind explicit approval, while guest mutation stays with the separately selected MCP and is currently contract-only.

## Layer map

| Layer | Responsibility | Status |
|---|---|---|
| 1. Discovery | Curated candidate set plus live evidence-backed review queue | **Implemented**: 11-server snapshot in `data/servers.json`; live GitHub + MCP Registry + optional Glama connector in `scripts/discover_candidates.py`; review-only promotion diff in `scripts/promote_candidate.py`. See [`docs/discovery.md`](discovery.md) and [`docs/promotion.md`](promotion.md). |
| 2. Decision | Environment assessment, 12 hard gates, composite scoring, typed route | **Implemented and validated**: `mcp/src/steering.ts`, `data/steering.json`, six tools, 100-case regression simulation. Optional Jev/Laya-shaped adapter in [`docs/decision-adapter.md`](decision-adapter.md). |
| 3. Provisioning | Install a pinned version of the selected MCP and register it with the client | **Implemented**: `scripts/provision_mcp.py` with plan/show/apply/rollback, SHA pinning, hash verification, config backup, and explicit approval token. See [`docs/provisioning.md`](provisioning.md). |
| 4. Verification | Smoke-test the installed MCP and record typed evidence | **Implemented**: `scripts/verify_install.mjs` writes an evidence transcript plus advisory index feedback. See [`docs/verification.md`](verification.md). |
| 5. Operations | Task-specific runbooks, starting with guest disk expansion | **Partially implemented**: `scripts/plan_disk_expansion.py` performs read-only diagnosis, gated step planning, and host verification; `scripts/guest_operations.py` validates approval-bound contracts but refuses execution. See [`docs/runbooks/disk-expansion.md`](runbooks/disk-expansion.md) and [`docs/guest-operations.md`](guest-operations.md). |

Data flow:

```text
operator need
   → [1] discovery candidates (review queue) + curated snapshot
   → [1] promotion diff, reviewed by a human before any index edit
   → [2] environment assessment + hard gates → needs_input | review | auto
   → [2] optional soft-signal adapter (cannot change gates)
   → [5] task runbook + read-only diagnostics + gated step plan
   → explicit approval
   → [3] provision pinned MCP (or [5] guest contract via that MCP)
   → [4] verify + evidence log + advisory feedback → human review into [1]
```

## Why the layers are separate

A single component that discovers, installs, and executes arbitrary community MCPs would be a supply-chain risk. The repository already documents blind spots that become more dangerous under automation:

- no official Oracle VirtualBox MCP; most projects have a bus factor of 1;
- guest credentials passed as `VBoxManage guestcontrol` arguments can leak into logs;
- anonymous `vboxwebsrv` on port 18083;
- MCP protocol revision drift (`2026-07-28` versus SDK v1.x);
- link rot and unverified tool counts.

Therefore:

- The discovery server stays **read-only** and never invokes `VBoxManage`.
- Exact requirements stay in **deterministic code gates**. A decision model may interpret soft signals; it may not authorize compatibility, licensing, or safety.
- Provisioning requires an **explicit approval token**, a pinned commit, a hash-checked plan, and a config backup.
- The disk planner runs only read commands and emits approval-gated steps; it never mutates a VM.
- Guest operations produce contracts with distinct approval IDs; the `execute` command is refused until a secure channel is designed.
- Verification feedback and promotion output are advisory; neither edits the curated index.
- Guest credentials must never be passed in process arguments.

## The Jev/Laya inspiration, precisely

Jev (TypeSafe AI) and Laya (Convai Innovations) are decision models that return typed `choice`, `score`, and `noul` judgments with calibrated probabilities, plus `abstain`, `prediction_set`, and `route` in newer Laya output. See the [decision-model overview](https://runware.ai/blog/jev-laya-and-the-emerging-role-of-decision-models) and the [Laya repository](https://github.com/NandhaKishorM/laya).

This repository borrows the **output shape and routing discipline**, not a hosted dependency:

- `route` gates the decision, not raw confidence;
- `needs_input` and `review` are first-class outcomes;
- exact constraints are enforced in code before any scoring.

The adapter documented in [`docs/decision-adapter.md`](decision-adapter.md) supports a local deterministic mode and an optional remote endpoint. In both modes it only reads soft signals; hard gates remain in code.

## Discussion record (2026-11-30)

1. **"What can I use it for?"** → Six read-only tools; see [`docs/capabilities.md`](capabilities.md). It decides which external MCP to use; it does not control VMs.
2. **"Will it choose the right MCP for my need?"** → Yes, conditionally. It refuses to guess; hard gates plus weighted soft scoring produce a ranked result with evidence. Real test: `1 of 11` passed under a strict Windows/GUI/e2e profile.
3. **"Can we create 100 simulations and track which MCP gets hit?"** → Yes. Results and evidence are in [`docs/simulations.md`](simulations.md).
4. **"Is this one repo enough to auto-discover, auto-install, and auto-use the best MCP?"** → Not by itself. It was the decision layer, not the installer. Layers 1–4 are now implemented here, but discovery output stays a review queue and installation still requires explicit approval. Guest execution remains with the selected MCP.
5. **"Can it help when I add a VHD but the guest OS still shows the old space?"** → Yes for diagnosis, planning, and host verification. The VirtualBox Extension Pack is **not** the solution for disk expansion. Guest partition/filesystem mutation needs the selected MCP and an approval token.

## Roadmap

| Phase | Deliverable | Status |
|---|---|---|
| 1. Validate decisions | 100 stratified simulations with raw logs and a baseline hash file | **Done**: 400 tool calls, 100/100 deterministic, five assertions passed |
| 2. Live discovery | Read-only GitHub/Registry/Glama connector producing evidence-backed candidates | **Done**: 23 candidates in the first run; Glama supported when an API key is set |
| 3. Optional model adapter | Local Laya/Jev-shaped soft-signals only; hard gates unchanged | **Done**: typed local adapter plus optional remote endpoint with abstain/fallback |
| 4. Consent-gated provisioning and verification | Pinned install plan, approval token, rollback, post-install smoke test | **Done in code**: plan executed for `chryaner/mcp-virtualbox`; no plan was applied |
| 5. Guest operations | Execute approved guest partition/filesystem steps through the selected MCP | **Contract only**: read-only planner and approval-bound contract scaffold are implemented; mutation still needs a guest channel and explicit per-step approval |

## Current evidence

- Public repository: https://github.com/sandikodev/awesome-virtualbox-mcp
- Latest implementation commit at the time of writing: see `git log -1`; all commits are authored `Sandikodev <33443311+sandikodev@users.noreply.github.com>`.
- Tests: 26 Node tests and 13 Python unit tests.
- OpenCode integration: `opencode mcp list` reports `awesome-vbox` and `windows` connected; `verify_install.mjs` reports `pass` for `awesome-vbox`.
- External submissions: mcpHQ PR [#1131](https://github.com/mcpHQ/awesome-mcp-servers/pull/1131) and TensorBlock PR [#7378](https://github.com/TensorBlock/awesome-mcp-servers/pull/7378), both open and mergeable. punkpeye is deferred until a Glama listing backlink exists.

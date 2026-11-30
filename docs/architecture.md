# Architecture and roadmap

Status: **layer 1 and 2 implemented; layers 3–5 planned**. This document records the target architecture for turning `awesome-virtualbox-mcp` from a read-only index into the decision core of a larger agentic workflow. It is based on the design discussion of `2026-11-30`.

## Goal

An operator should be able to describe a real problem in natural language — for example, "I added disk space but LiberNT still shows the old size" — and have an agent:

1. confirm the environment facts,
2. discover or select the right MCP for the task,
3. run read-only diagnostics,
4. propose a plan with evidence and explicit approval points,
5. execute only the approved steps,
6. verify the result and record evidence.

The current repository covers steps 1–2 and part of step 3. Steps 4–6 require separate, consent-gated components.

## Layer map

| Layer | Responsibility | Status |
|---|---|---|
| 1. Discovery | Curated candidate set with activity, features, blind spots, and evidence | **Implemented**: static snapshot of 11 servers in `data/servers.json`. **Planned**: live GitHub API + MCP Registry + Glama connector. |
| 2. Decision | Environment assessment, hard gates, composite scoring, typed route | **Implemented and validated**: `mcp/src/steering.ts`, `data/steering.json`, `assess_environment`, gated `recommend_for_client`, plus 12 hard gates and a 100-case regression simulation. **Planned**: optional real Laya/Jev adapter for soft signals only. |
| 3. Provisioning | Install a pinned version of the selected MCP and register it with the client | **Planned**: dry-run, explicit approval, version pinning, rollback. |
| 4. Verification | Smoke-test the installed MCP, record which MCP was actually used, feed findings back | **Planned**. |
| 5. Operations | Task-specific runbooks, starting with guest disk expansion | **Planned**: see [`docs/runbooks/disk-expansion.md`](runbooks/disk-expansion.md). |

Data flow:

```text
operator need
   → [1] discovery candidates (static now, live later)
   → [2] environment assessment + hard gates → needs_input | review | auto
   → [5] task runbook + read-only diagnostics
   → approval
   → [3] provision / execute (separate component, consent-gated)
   → [4] verify + evidence log → feedback into [1]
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
- Provisioning and execution require **explicit approval**, pinned commits/tags, and a rollback path.
- Guest credentials must never be passed in process arguments.

## The Jev/Laya inspiration, precisely

Jev (TypeSafe AI) and Laya (Convai Innovations) are decision models that return typed `choice`, `score`, and `noul` judgments with calibrated probabilities, plus `abstain`, `prediction_set`, and `route` in newer Laya output. See the [decision-model overview](https://runware.ai/blog/jev-laya-and-the-emerging-role-of-decision-models) and the [Laya repository](https://github.com/NandhaKishorM/laya).

This repository borrows the **output shape and routing discipline**, not a hosted dependency:

- `route` gates the decision, not raw confidence;
- `needs_input` and `review` are first-class outcomes;
- exact constraints are enforced in code before any scoring.

An optional future adapter could replace soft-signal heuristics with real local Laya decisions, provided it keeps the same profile contract, the same hard gates, and an explicit abstain path. It would still not install anything.

## Discussion record (2026-11-30)

The following questions were asked and answered during the design discussion:

1. **"What can I use it for?"** → Six read-only tools; see [`docs/capabilities.md`](capabilities.md). It decides which external MCP to use; it does not control VMs.
2. **"Will it choose the right MCP for my need?"** → Yes, conditionally. It refuses to guess; hard gates plus weighted soft scoring produce a ranked result with evidence. Real test: `1 of 11` passed under a strict Windows/GUI/e2e profile.
3. **"Can we create 100 simulations and track which MCP gets hit?"** → Yes. Design and record schema are in [`docs/simulations.md`](simulations.md).
4. **"Is this one repo enough to auto-discover, auto-install, and auto-use the best MCP?"** → No. It is the decision layer, not the installer. The four missing layers are listed above.
5. **"Can it help when I add a VHD but the guest OS still shows the old space?"** → That is the first end-to-end scenario. See the runbook. Note that the VirtualBox Extension Pack is **not** the solution for disk expansion.

## Roadmap

| Phase | Deliverable | Status |
|---|---|---|
| 1. Validate decisions | 100 stratified simulations with raw logs and a baseline hash file | **Done**: 400 tool calls, 100/100 deterministic, five assertions passed; see `simulations/` |
| 2. Live discovery | Read-only GitHub/Registry/Glama connector producing evidence-backed candidates | Planned |
| 3. Optional model adapter | Local Laya/Jev-shaped soft-signals only; hard gates unchanged | Planned |
| 4. Consent-gated provisioning | Install pinned MCP, register with client, dry-run and rollback | Planned |
| 5. Verification and feedback | Smoke test, evidence log, index correction | Planned |

## Current evidence

- Public repository: https://github.com/sandikodev/awesome-virtualbox-mcp
- Latest verified commit at the time of writing: `5fd24af`, author `Sandikodev <33443311+sandikodev@users.noreply.github.com>`.
- CI: green on both `data` and `mcp` jobs.
- OpenCode integration: `opencode mcp list` reports `awesome-vbox` and `windows` connected.
- External submissions: mcpHQ PR [#1131](https://github.com/mcpHQ/awesome-mcp-servers/pull/1131) and TensorBlock PR [#7378](https://github.com/TensorBlock/awesome-mcp-servers/pull/7378), both open and mergeable. punkpeye is deferred until a Glama listing backlink exists.

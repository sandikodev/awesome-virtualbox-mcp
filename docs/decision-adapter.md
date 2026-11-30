# Optional Jev/Laya decision adapter

Status: **implemented on 2026-11-30**. Source: `mcp/src/decision-adapter.ts`. Tests: `mcp/tests/decision-adapter.test.mjs`.

## Scope

The adapter produces a typed soft judgment shaped like Jev/Laya output:

```json
{
  "choice": "possible_fit",
  "score": 0.82,
  "noul": 0.18,
  "probability": 0.82,
  "abstain": false,
  "route": "use",
  "source": "local-heuristic-v1"
}
```

It receives only the already-computed soft signals (`workflowFit`, `evidenceStrength`, `safety`, `activity`, `tokenFit`, `portability`, `docs`). It never sees or changes required profile fields, hard gates, or the `assess_environment` route.

## Two modes

| Mode | Trigger | Behavior |
|---|---|---|
| Local (default) | No environment variable | Deterministic typed judgment from the soft signals. No network call. |
| Remote (optional) | `AWESOME_VBOX_DECISION_ENDPOINT` points to an HTTP endpoint | POSTs `{contract, signals, note}` and validates the typed response. Invalid shape, non-2xx, or timeout returns `abstain: true` and falls back to the local judgment. |

Start the MCP server with the endpoint set to enable remote mode:

```bash
AWESOME_VBOX_DECISION_ENDPOINT=http://127.0.0.1:8080/decide node mcp/dist/index.js
```

## Live check on `2026-11-30`

A direct JSON-RPC call to the built MCP server produced:

```text
{"negotiatedProtocol":"2025-11-25"}
{"label":"incomplete","route":"needs_input","recommendations":[]}
{"label":"complete","route":"auto","recommendations":["chryaner/mcp-virtualbox","nonoskygt/TCLLM","axcel-blade/VirtualBox-MCP"],"passedCount":3,"decisionAdapter":{"choice":"strong_fit","score":0.718,"noul":0.282,"probability":0.718,"abstain":false,"route":"use","source":"local-heuristic-v1","reason":"Typed judgment from 7 local soft signals; hard gates unchanged."}}
```

The incomplete profile produced zero recommendations and no adapter judgment, confirming that the adapter stays behind the hard gates.

## What a remote model may not do

- It may not turn `needs_input` or `review` into recommendations.
- It may not add a server that failed a hard gate.
- It may not invent a profile value.
- It may not change the route produced by `assess_environment`.

The regression test `remote adapter cannot override a hard gate` sends a remote decision of `score: 1, route: use` for an empty profile and confirms the recommendation list is still empty.

## Why the local mode stays the default

Exact constraints belong in deterministic code. A generative model may help interpret ambiguous soft signals, but compatibility, licensing, safety, and protocol requirements are not interpretation tasks. Keeping local mode deterministic also makes the 100-case simulation baseline meaningful: any decision change after a data or rule edit is attributable to that edit.

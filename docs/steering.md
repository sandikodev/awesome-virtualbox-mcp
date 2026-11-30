# Environment-first steering layer

This repository uses a **JEV/Laya-shaped decision layer** before any recommendation is made.

Jev (TypeSafe AI) and Laya (Convai Innovations) are decision models: they return typed `choice`, `score`, and `noul` judgments instead of generated prose. Newer Laya output also includes `abstain`, `prediction_set`, and `route`. See the [decision-model overview](https://runware.ai/blog/jev-laya-and-the-emerging-role-of-decision-models) and the [Laya repository](https://github.com/NandhaKishorM/laya).

We apply the same shape locally, with one important rule from the same literature:

> Exact requirements stay in code. A decision model interprets; it does not authorize.

Host OS, license, client compatibility, read-only policy, and credential handling are enforced by deterministic gates in [`data/steering.json`](../data/steering.json). Only soft fit signals are scored. The generative model explains the result; it does not invent it.

## Why this exists

A recommendation without environment context is a guess. Examples of wrong assumptions this layer prevents:

- recommending a Windows-only all-in-one server on Linux;
- ignoring the `2026-07-28` MCP protocol revision;
- accepting a `NOASSERTION` license for production;
- choosing a 54-tool server for a tight token budget;
- enabling anonymous `vboxwebsrv` on port 18083 against a security policy.

## Agent contract

Before calling `recommend_for_client`, an agent **must**:

1. Collect the required profile fields from the user.
2. Call `assess_environment(profile)`.
3. If `route` is `needs_input`, ask only for the missing fields and stop. Do not rank.
4. If `route` is `review`, present assumptions and ask for confirmation.
5. Only when `route` is `auto` may it call `recommend_for_client(profile)`.

Never infer a value from a star count, a README tone, or a previous session. If a field is not confirmed, it is missing.

## Profile shape

```json
{
  "host": {
    "os": "Windows 11",
    "virtualboxVersion": "7.2.22",
    "accessMode": "local-stdio",
    "privileges": "standard-user",
    "vboxwebsrvAllowed": false
  },
  "guest": {
    "os": "Windows 11",
    "mode": "existing-vm",
    "existingVmUuid": "79337b7d-b1eb-49c0-ab69-695c02def056"
  },
  "workflow": {
    "taskClass": "gui_automation",
    "needsVisionLoop": true,
    "needsSerial": false
  },
  "client": {
    "name": "opencode",
    "protocolRevision": "2026-07-28",
    "lazyToolLoading": true
  },
  "safety": {
    "readOnlyRequired": false,
    "allowGuestCredentials": false
  },
  "constraints": {
    "tokenBudget": 40,
    "productionUse": false
  },
  "evidence": {
    "requireE2e": true
  }
}
```

Required fields are listed in [`data/steering.json`](../data/steering.json). Optional fields refine gates but never replace required ones. Some task classes add conditional required fields: `disk_resize` requires `guest.existingVmUuid`, `host.diskIdentifier`, `host.snapshotPolicy`, and `workflow.storageAction` before any ranking can occur.

The hard gates are `host_os`, `client_support`, `protocol_revision`, `license`, `read_only`, `guest_credentials`, `vboxwebsrv_auth`, `token_budget`, `required_evidence`, `vagrant_requirement`, `guest_command_channel`, and `workflow_fit`. The last two were added from real test findings: disk expansion needs SSH or WinRM, and a candidate with zero workflow fit must not be ranked just because it scores well elsewhere.

## Decision output

`assess_environment` returns a typed decision object:

```json
{
  "status": "needs_input",
  "route": "needs_input",
  "missing": ["host.virtualboxVersion", "client.protocolRevision"],
  "assumptions": [],
  "environment_readiness": {
    "type": "score",
    "value": "partial",
    "criteria": ["missing", "partial", "complete"]
  },
  "gates": [],
  "nextQuestions": [
    "Which VirtualBox version is installed on the host?",
    "Which MCP protocol revision does your client use?"
  ]
}
```

`recommend_for_client` refuses to rank unless `route` is `auto`. When it does rank, every result carries:

- `why` — matched profile fields and evidence;
- `why_not` — hard-gate failures for rejected candidates;
- `assumptions_used` — always empty in `auto` mode;
- `evidence` — links into `data/servers.json` and the upstream repo;
- `next_checks` — smoke tests the user should run on the real host.

## Composite scoring

Soft signals are normalized to `0..1` and weighted:

| Signal | Weight |
|---|---:|
| `workflowFit` | 30% |
| `evidenceStrength` | 20% |
| `safety` | 20% |
| `activity` | 10% |
| `tokenFit` | 10% |
| `portability` | 5% |
| `docs` | 5% |

Ties break on `lastChecked`, then `stars`, then `repo`. Hard gates run before scoring, so a disqualified server never receives a score.

## Optional Jev/Laya adapter

This layer is intentionally model-agnostic. A future adapter can replace the deterministic soft-signal scores with real Laya `choice`/`score`/`noul` calls, provided it keeps:

- the same required profile contract;
- the same hard gates in code;
- gating on `route`, not on raw confidence;
- an explicit `abstain`/`review` path;
- no credentials and no `VBoxManage` execution.

Until such an adapter is added and calibrated on real examples, the local rule engine is the honest default. A confidently wrong typed answer is still wrong; code must remain the authority for exact constraints.

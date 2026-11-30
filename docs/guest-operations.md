# Guest operations contract

Status: **contract only on 2026-11-30**. Script: `scripts/guest_operations.py`. No execution layer is enabled.

The disk planner emits approval-gated steps. This tool validates one of those steps and prints the contract a future executor would have to honor.

## Commands

```bash
python3 scripts/guest_operations.py contract \
  --plan /tmp/opencode/disk-expansion/disk-<timestamp>.json \
  --step h1 \
  --approve <plan-id>-h1

python3 scripts/guest_operations.py execute \
  --plan /tmp/opencode/disk-expansion/disk-<timestamp>.json \
  --step h1 \
  --approve <plan-id>-h1
```

`contract` succeeds only when the plan hash is valid, the step is a mutation with `requiresApproval: true`, and `--approve` exactly equals the step's `approvalId`.

`execute` is intentionally refused. It exists to make the boundary explicit; there is no secure guest command channel selected or configured in this repository.

## Contract fields

- `executable: false` — no command is run.
- `commandTemplate` — the exact command template from the plan, with placeholders.
- `credentialsInArguments: false` — enforced by scanning the command for password, secret, token, and credential terms.
- `rollbackApprovalId` — a distinct approval token required for rollback.
- `preconditions` — review, exact approval, and rollback checkpoint checks.
- `guestVerificationRequired: true` — host capacity alone does not prove success.

## Why execution remains separate

Guest partition and filesystem work is the highest-risk part of the loop. It requires a selected MCP with SSH or WinRM, a credential channel that does not place secrets in process arguments, and per-step consent. Those facts are environment-specific and are gated by `assess_environment` before any candidate is recommended.

See [`docs/runbooks/disk-expansion.md`](runbooks/disk-expansion.md) for the read-only diagnosis and planning phases.

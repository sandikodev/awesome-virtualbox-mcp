# Consent-gated provisioning

Status: **implemented on 2026-11-30**. Script: `scripts/provision_mcp.py`. This is the only component in the repository that can change local state, and it does so only with an explicit approval token.

## Commands

```bash
# 1. Read-only plan (single repo or multi-repo stack). Resolves pinned commits and prints config diffs.
python3 scripts/provision_mcp.py plan --repo chryaner/mcp-virtualbox --client antigravity
python3 scripts/provision_mcp.py plan-stack --repos Rishaad-AWN/mcp-virtualbox,danielharderpi-png/mcp-virtualbox --client opencode

# 2. Inspect a stored plan.
python3 scripts/provision_mcp.py show --plan /tmp/opencode/provision/<id>.json

# 3. After review, mark it executable. The token must equal the plan id.
python3 scripts/provision_mcp.py approve --plan /tmp/opencode/provision/<id>.json --approve <id>

# 4. Execute only the approved, re-signed plan (--init-config creates a new client config if absent).
python3 scripts/provision_mcp.py apply --plan /tmp/opencode/provision/<id>.json --approve <id>

# 5. Restore the config backup.
python3 scripts/provision_mcp.py rollback --plan /tmp/opencode/provision/<id>.json --approve <id>
```

## Safety rules

- Every plan pins a commit SHA. Floating branches are never installed.
- `apply` refuses to run unless `--approve` exactly matches the plan id.
- `apply` verifies the stored `planHash` against the plan content. Any unapproved edit to a plan file invalidates its hash and stops execution.
- Only the `approve` command can turn `dryRun: true` into `dryRun: false`. It records `approvedAt` and recomputes the hash in the same step, so a freshly generated plan cannot be applied.
- `approve` refuses a plan with `entryConfirmed: false`, which is how unconfirmed Python and unknown-runtime plans are blocked.
- The config file is backed up before any write. Rollback restores that exact backup.
- No credentials are passed in arguments or environment entries. Environment keys in the generated config entry are empty.
- The generated config entry uses `protocol: auto`, avoiding the `2026-07-28` SDK v1.x negotiation failure documented in [`docs/clients/opencode.md`](clients/opencode.md).
- OpenCode is **not** reloaded automatically. The operator controls reload.
- Duplicate server names are refused instead of overwritten.

## Runtime and multi-client detection

Plans detect `node` (TypeScript/JavaScript), `go` (Go static binaries), and `python` (Python repos). Node plans include clone, pinned SHA checkout, `npm install`, and `npm run build`. Go plans include clone, pinned SHA checkout, and `go build`. Python plans stop before execution unless `--entry` is provided explicitly, so module entry points are never guessed silently.

Supported `--client` formats: `opencode` (`mcp.servers`), `vscode` (`servers`), and `antigravity`, `claude-code`, `claude-desktop`, `cursor`, `gemini-cli`, `pi` (`mcpServers`). Curated repos with `readOnlyMode` automatically receive `VBOX_READONLY=1` in their generated config environment.

## What was actually run in this repository

Only `plan` was executed, for `chryaner/mcp-virtualbox`. It pinned commit `e821a757b8325cd110c350ad88946becf5d7c83c` (`v1.0.1`) and produced plan `prov-e821a757-20261130T035821Z`. The `approve` and rollback paths were exercised only in temporary unit-test directories. **No plan was applied to the live config.** The OpenCode config was not modified by provisioning.

## Supply-chain warning

Installing a community MCP means running its code with your permissions. Review the pinned source, its dependency tree, and its tool annotations before approval. The decision engine can recommend a candidate; it cannot make that installation safe for you.

## Tests

`scripts/tests/test_provision.py` verifies pinning, absence of credential strings, refusal without an exact approval token, hash-tamper detection, config backup, apply, and rollback.

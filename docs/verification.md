# Post-install verification

Status: **implemented on 2026-11-30**. Script: `scripts/verify_install.mjs`.

## What it does

The verifier reads an MCP server entry from OpenCode (`mcp.servers`), Antigravity/Claude/Cursor/Gemini/Pi (`mcpServers`), or VS Code (`servers`) configs, spawns it over stdio, performs an MCP handshake, lists tools, and calls `status` when that tool exists. It writes a full timestamped JSON-RPC transcript plus a short report to `/tmp/opencode/verify-<server>.json`.

```bash
node scripts/verify_install.mjs awesome-vbox
node scripts/verify_install.mjs rishaad-awn-mcp-virtualbox --client antigravity --allow-mutating
node scripts/verify_install.mjs chryaner-mcp-virtualbox --out /tmp/opencode/verify-chryaner.json --allow-mutating
```

## Report fields

- `verdict`: `pass` or `fail`.
- `negotiatedProtocol`: the protocol the server actually accepted.
- `tools`: the advertised tool names.
- `status`: structured `status` output when available.
- `environmentKeys`: names of configured environment keys, never their values.
- `errors`: empty on a pass.

A server fails verification if it advertises no tools, reports `readOnly: false`, or reports `invokesVBoxManage: true`.

## Advisory feedback file

Every run also writes a separate feedback JSON, by default `verify-<server>-feedback.json` next to the evidence file. It contains:

- `suggestions`: proposed corrections such as `features.readOnlyMode` or an added blind spot;
- `observations`: protocol, tools, environment key names, and reported safety flags;
- `changesApplied: false`, because the verifier never edits `data/servers.json`.

Use `--feedback PATH` to choose another location. This file is the input to a human review, not an automatic index update.

## Real run

`node scripts/verify_install.mjs awesome-vbox` returned `verdict: pass`, negotiated protocol `2025-11-25`, all six tools, `serverCount: 11`, `readOnly: true`, and `invokesVBoxManage: false`. Evidence: `/tmp/opencode/verify-awesome-vbox.json`. Advisory feedback: `/tmp/opencode/verify-awesome-vbox-feedback.json` with zero suggestions.

## Limits

This is a handshake and tool-catalog smoke test. It does not prove that a server's VM operations work. Those must be tested against a disposable VM with explicit approval.

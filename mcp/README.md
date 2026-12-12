# awesome-virtualbox-mcp discovery & orchestration server

A small, **read-only** MCP server that acts as the decision core and capability mapper for managing VirtualBox across personal labs, GNS3 topologies, headless servers, and GUI desktop VMs.

- Never invokes `VBoxManage`.
- Does not modify VMs or client config files.
- Does not store credentials.
- Local data only: [`../data/servers.json`](../data/servers.json) and [`../data/steering.json`](../data/steering.json).

## Tools (8 Read-Only)

| Tool | Purpose |
|---|---|
| `list_virtualbox_mcp_servers` | List servers and metrics, with optional keyword filtering (`gns3`, `headless`, `serial`, `forensics`). |
| `compare_servers` | Compare 2–5 servers by metrics and a feature matrix. |
| `get_blindspots` | Cross-ecosystem blind spots or blind spots for a single server. |
| `assess_environment` | Validate a host/guest/workflow/displayMode/labType profile and return a typed `needs_input`, `review`, or `auto` route. |
| `recommend_for_client` | Recommend servers only from a confirmed profile; otherwise return `needs_input`/`review` with no ranking. |
| `map_lab_capabilities` | Map Personal Lab, GNS3, Headless, GUI, ISO, Forensics, or Multi-Hypervisor workflows into a composed primary + companion stack. |
| `plan_provisioning` | Generate a read-only install plan, client config snippet (8 clients), and exact `scripts/provision_mcp.py` commands. |
| `status` | Data age, entry count, and metric sources. |

All tools carry the MCP annotations `readOnlyHint: true`, `destructiveHint: false`, `idempotentHint: true`, `openWorldHint: false`.

## Build & test

```bash
npm install
npm test
```

Run manually:

```bash
npm run build
node dist/index.js
```

The server uses stdio. Error logs go to stderr, not stdout.

## Client configuration

See [`../docs/clients/`](../docs/clients/). Example for Antigravity / Claude / Cursor / Gemini CLI / Pi (`mcpServers`):

```json
{
  "mcpServers": {
    "awesome-vbox": {
      "command": "node",
      "args": ["/path/to/awesome-virtualbox-mcp/mcp/dist/index.js"]
    }
  }
}
```

VS Code uses the `servers` key instead of `mcpServers`; OpenCode uses `mcp.servers`.

## Environment-first recommendations

`recommend_for_client` is gated. Agents must collect the user's confirmed host, guest, workflow, client, and safety facts, call `assess_environment`, and only rank when the route is `auto`. Missing or unconfirmed facts return `needs_input` or `review` with `recommendations: []`. Exact requirements (host OS family, client aliases, license, read-only, credentials, token budget) are enforced in code; only soft fit signals are scored. See [`../docs/steering.md`](../docs/steering.md).

## Data paths

By default, the server reads `../../data/servers.json` and `../../data/steering.json` relative to `dist/index.js`. For testing or forks, override with `AWESOME_VBOX_DATA` and `AWESOME_VBOX_STEERING`.

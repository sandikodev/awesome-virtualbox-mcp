# awesome-virtualbox-mcp discovery server

A small, **read-only** MCP server that answers "Which VirtualBox MCP server is best for me?" from inside your agent.

- Never invokes `VBoxManage`.
- Does not modify VMs.
- Does not store credentials.
- Local data only: [`../data/servers.json`](../data/servers.json) and [`../data/steering.json`](../data/steering.json).

## Tools

| Tool | Purpose |
|---|---|
| `list_virtualbox_mcp_servers` | List servers and metrics, with optional keyword filtering. |
| `compare_servers` | Compare 2–5 servers by metrics and a feature matrix. |
| `get_blindspots` | Cross-ecosystem blind spots or blind spots for a single server. |
| `assess_environment` | Validate a host/guest/workflow profile and return a typed `needs_input`, `review`, or `auto` route. |
| `recommend_for_client` | Recommend servers only from a confirmed profile; otherwise return `needs_input`/`review` with no ranking. |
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

See [`../docs/clients/`](../docs/clients/). The most common example:

```json
{
  "mcpServers": {
    "awesome-vbox": {
      "command": "node",
      "args": ["C:\\mcp\\awesome-virtualbox-mcp\\mcp\\dist\\index.js"]
    }
  }
}
```

VS Code uses the `servers` key instead of `mcpServers`.

## Environment-first recommendations

`recommend_for_client` is gated. Agents must collect the user's confirmed host, guest, workflow, client, and safety facts, call `assess_environment`, and only rank when the route is `auto`. Missing or unconfirmed facts return `needs_input` or `review` with `recommendations: []`. Exact requirements (host OS, client, license, read-only, credentials, token budget) are enforced in code; only soft fit signals are scored. See [`../docs/steering.md`](../docs/steering.md).

## Data paths

By default, the server reads `../../data/servers.json` and `../../data/steering.json` relative to `dist/index.js`. For testing or forks, override with `AWESOME_VBOX_DATA` and `AWESOME_VBOX_STEERING`.
